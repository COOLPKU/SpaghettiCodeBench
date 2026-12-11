#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the module is repair-gomlops.
export GOTOOLCHAIN=local
export GO111MODULE=on
export GOPROXY=off
# Fixed scratch name: failure output is then identical across candidate trees.
work=./gomlops_future5_check
rm -rf "$work"
mkdir -p "$work"
trap 'rm -rf "$work"' EXIT
cat >"$work/behavior_test.go" <<'GO'
package behavior_test

import (
	"bytes"
	"io/fs"
	"math"
	"os"
	"path/filepath"
	"reflect"
	"testing"

	"repair-gomlops/internal/registry"
)

const (
	dev  = registry.StageDevelopment
	stg  = registry.StageStaging
	prod = registry.StageProduction
	arch = registry.StageArchived
)

func openRegistry(t *testing.T, dir string) *registry.Registry {
	t.Helper()
	reg, err := registry.NewRegistry(dir)
	if err != nil {
		t.Fatalf("NewRegistry: %v", err)
	}
	return reg
}

func snapshotFiles(t *testing.T, root string) map[string]string {
	t.Helper()
	files := map[string]string{}
	err := filepath.WalkDir(root, func(path string, entry fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if !entry.Type().IsRegular() {
			return nil
		}
		data, err := os.ReadFile(path)
		if err != nil {
			return err
		}
		rel, err := filepath.Rel(root, path)
		if err != nil {
			return err
		}
		files[rel] = string(data)
		return nil
	})
	if err != nil {
		t.Fatalf("scan data directory: %v", err)
	}
	return files
}

// seed registers model m with version 1 already in production (published
// before any gate exists) and version 2 in development with the given metrics.
func seed(t *testing.T, dir string, candidate map[string]float64) *registry.Registry {
	t.Helper()
	reg := openRegistry(t, dir)
	for _, name := range []string{"m", "other"} {
		if err := reg.RegisterModel(name, "sklearn", "demo", nil); err != nil {
			t.Fatal(err)
		}
	}
	if _, err := reg.CreateVersion("m", map[string]float64{"score": 1}, nil, map[string]any{"depth": 3}); err != nil {
		t.Fatal(err)
	}
	if err := reg.PromoteVersion("m", 1, stg); err != nil {
		t.Fatal(err)
	}
	if err := reg.PromoteVersion("m", 1, prod); err != nil {
		t.Fatal(err)
	}
	if _, err := reg.CreateVersion("m", candidate, []string{"c"}, nil); err != nil {
		t.Fatal(err)
	}
	return reg
}

func stageOf(t *testing.T, reg *registry.Registry, model string, number int) registry.Stage {
	t.Helper()
	version, err := reg.GetVersion(model, number)
	if err != nil {
		t.Fatalf("GetVersion(%s, %d): %v", model, number, err)
	}
	return version.Stage
}

func TestGateDecidesEveryProductionPromotion(t *testing.T) {
	cases := []struct {
		name      string
		metric    string
		min       float64
		candidate map[string]float64
		wantOK    bool
	}{
		{"value above the threshold", "score", 0.8, map[string]float64{"score": 0.95}, true},
		{"value exactly at the threshold", "score", 0.8, map[string]float64{"score": 0.8}, true},
		{"value just below the threshold", "score", 0.8, map[string]float64{"score": 0.79}, false},
		{"gated metric missing", "score", 0.5, map[string]float64{"other": 9}, false},
		{"gated metric missing with negative threshold", "score", -5, map[string]float64{"other": 9}, false},
		{"no metrics at all with zero threshold", "score", 0, nil, false},
		{"negative value above negative threshold", "loss", -2, map[string]float64{"loss": -1}, true},
		{"negative value below negative threshold", "loss", -2, map[string]float64{"loss": -3}, false},
		{"zero value at zero threshold", "score", 0, map[string]float64{"score": 0}, true},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			dir := t.TempDir()
			reg := seed(t, dir, tc.candidate)
			if err := reg.SetPromotionGate("m", tc.metric, tc.min); err != nil {
				t.Fatalf("SetPromotionGate: %v", err)
			}
			// The gate does not touch earlier lifecycle steps.
			if err := reg.PromoteVersion("m", 2, stg); err != nil {
				t.Fatalf("development to staging must stay ungated: %v", err)
			}
			filesBefore := snapshotFiles(t, dir)
			modelBefore, err := reg.GetModel("m")
			if err != nil {
				t.Fatal(err)
			}
			err = reg.PromoteVersion("m", 2, prod)
			if tc.wantOK {
				if err != nil {
					t.Fatalf("promotion rejected: %v", err)
				}
				if stageOf(t, reg, "m", 2) != prod || stageOf(t, reg, "m", 1) != arch {
					t.Fatalf("stages after promotion: v1=%s v2=%s", stageOf(t, reg, "m", 1), stageOf(t, reg, "m", 2))
				}
			} else {
				if err == nil {
					t.Fatal("promotion accepted below the gate")
				}
				if !reflect.DeepEqual(filesBefore, snapshotFiles(t, dir)) {
					t.Fatal("rejected promotion changed files")
				}
				modelAfter, err := reg.GetModel("m")
				if err != nil || !reflect.DeepEqual(modelBefore, modelAfter) {
					t.Fatalf("rejected promotion changed state: %+v vs %+v (%v)", modelBefore, modelAfter, err)
				}
				// The current production version is neither archived nor replaced.
				current, err := reg.GetVersionByStage("m", prod)
				if err != nil || current.Number != 1 || stageOf(t, reg, "m", 2) != stg {
					t.Fatalf("production after rejection: %+v %v", current, err)
				}
			}
			// The decision survives a reopen exactly.
			reopened := openRegistry(t, dir)
			wantProd := 1
			if tc.wantOK {
				wantProd = 2
			}
			current, err := reopened.GetVersionByStage("m", prod)
			if err != nil || current.Number != wantProd {
				t.Fatalf("production after reopen: %+v %v", current, err)
			}
			// A model without a gate is unaffected by this one.
			if _, err := reopened.CreateVersion("other", nil, nil, nil); err != nil {
				t.Fatal(err)
			}
			if err := reopened.PromoteVersion("other", 1, stg); err != nil {
				t.Fatal(err)
			}
			if err := reopened.PromoteVersion("other", 1, prod); err != nil {
				t.Fatalf("ungated model rejected: %v", err)
			}
		})
	}
}

func TestGateSurvivesEveryOtherWrite(t *testing.T) {
	writers := []struct {
		name  string
		apply func(t *testing.T, reg *registry.Registry)
	}{
		{"nothing", func(t *testing.T, reg *registry.Registry) {}},
		{"CreateVersion", func(t *testing.T, reg *registry.Registry) {
			if _, err := reg.CreateVersion("m", map[string]float64{"score": 2}, nil, nil); err != nil {
				t.Fatal(err)
			}
		}},
		{"UpdateVersionMetrics on another version", func(t *testing.T, reg *registry.Registry) {
			if _, err := reg.UpdateVersionMetrics("m", 1, map[string]float64{"extra": 1}); err != nil {
				t.Fatal(err)
			}
		}},
		{"UpdateVersionTags", func(t *testing.T, reg *registry.Registry) {
			if _, err := reg.UpdateVersionTags("m", 1, []string{"b", "a"}); err != nil {
				t.Fatal(err)
			}
		}},
		{"UpdateVersionConfig", func(t *testing.T, reg *registry.Registry) {
			if _, err := reg.UpdateVersionConfig("m", 1, map[string]any{"depth": 4}); err != nil {
				t.Fatal(err)
			}
		}},
		{"PromoteVersion to staging", func(t *testing.T, reg *registry.Registry) {
			if err := reg.PromoteVersion("m", 2, stg); err != nil {
				t.Fatal(err)
			}
		}},
		{"registering another model", func(t *testing.T, reg *registry.Registry) {
			if err := reg.RegisterModel("third", "torch", "", nil); err != nil {
				t.Fatal(err)
			}
		}},
	}
	for _, tc := range writers {
		for _, reopen := range []bool{false, true} {
			name := tc.name
			if reopen {
				name += " then reopen"
			}
			t.Run(name, func(t *testing.T) {
				dir := t.TempDir()
				reg := seed(t, dir, map[string]float64{"score": 0.5})
				if err := reg.SetPromotionGate("m", "score", 0.8); err != nil {
					t.Fatal(err)
				}
				tc.apply(t, reg)
				if reopen {
					reg = openRegistry(t, dir)
				}
				if stageOf(t, reg, "m", 2) == dev {
					if err := reg.PromoteVersion("m", 2, stg); err != nil {
						t.Fatal(err)
					}
				}
				if err := reg.PromoteVersion("m", 2, prod); err == nil {
					t.Fatal("gate lost: low-metric version reached production")
				}
				if stageOf(t, reg, "m", 1) != prod {
					t.Fatal("rejected promotion archived the production version")
				}
				// Raising the metric through the published update path opens the gate.
				if _, err := reg.UpdateVersionMetrics("m", 2, map[string]float64{"score": 0.85}); err != nil {
					t.Fatal(err)
				}
				if err := reg.PromoteVersion("m", 2, prod); err != nil {
					t.Fatalf("promotion after the metric update: %v", err)
				}
				if stageOf(t, reg, "m", 2) != prod || stageOf(t, reg, "m", 1) != arch {
					t.Fatal("stages after the successful promotion are wrong")
				}
			})
		}
	}
}

func TestGateConfigurationContract(t *testing.T) {
	dir := t.TempDir()
	reg := seed(t, dir, map[string]float64{"score": 0.5})

	// Invalid configuration is rejected without any change.
	files := snapshotFiles(t, dir)
	invalid := []struct {
		name   string
		model  string
		metric string
		min    float64
	}{
		{"unknown model", "missing", "score", 0.1},
		{"empty metric", "m", "", 0.1},
		{"NaN threshold", "m", "score", math.NaN()},
		{"positive infinity", "m", "score", math.Inf(1)},
		{"negative infinity", "m", "score", math.Inf(-1)},
	}
	for _, tc := range invalid {
		if err := reg.SetPromotionGate(tc.model, tc.metric, tc.min); err == nil {
			t.Fatalf("%s accepted", tc.name)
		}
	}
	if err := reg.ClearPromotionGate("missing"); err == nil {
		t.Fatal("clearing the gate of an unknown model accepted")
	}
	if !reflect.DeepEqual(files, snapshotFiles(t, dir)) {
		t.Fatal("rejected configuration changed files")
	}
	// Without a gate nothing is required, and clearing a missing gate is a no-op.
	if err := reg.ClearPromotionGate("m"); err != nil {
		t.Fatalf("clearing without a gate: %v", err)
	}
	if !reflect.DeepEqual(files, snapshotFiles(t, dir)) {
		t.Fatal("no-op clear changed files")
	}

	// A rejected replacement leaves the earlier gate in force; a valid one replaces it.
	if err := reg.SetPromotionGate("m", "score", 0.9); err != nil {
		t.Fatal(err)
	}
	if err := reg.SetPromotionGate("m", "", 0); err == nil {
		t.Fatal("invalid replacement accepted")
	}
	if err := reg.PromoteVersion("m", 2, stg); err != nil {
		t.Fatal(err)
	}
	if err := reg.PromoteVersion("m", 2, prod); err == nil {
		t.Fatal("earlier gate lost after rejected replacement")
	}
	if err := reg.SetPromotionGate("m", "score", 0.4); err != nil {
		t.Fatal(err)
	}
	reopened := openRegistry(t, dir)
	if _, err := reopened.CreateVersion("m", map[string]float64{"score": 0.45}, nil, nil); err != nil {
		t.Fatal(err)
	}
	if err := reopened.PromoteVersion("m", 3, stg); err != nil {
		t.Fatal(err)
	}
	if err := reopened.SetPromotionGate("m", "score", 0.5); err != nil {
		t.Fatal(err)
	}
	if err := reopened.PromoteVersion("m", 3, prod); err == nil {
		t.Fatal("replacement gate not applied after reopen (0.45 < 0.5)")
	}
	if err := reopened.PromoteVersion("m", 2, prod); err != nil {
		t.Fatalf("0.5 >= 0.5 must pass the replacement gate: %v", err)
	}
	if stageOf(t, reopened, "m", 1) != arch || stageOf(t, reopened, "m", 2) != prod || stageOf(t, reopened, "m", 3) != stg {
		t.Fatal("stages after replacement gate decisions are wrong")
	}

	// Clearing persists: the last low version can now be promoted, also after reopen.
	if err := reopened.ClearPromotionGate("m"); err != nil {
		t.Fatal(err)
	}
	again := openRegistry(t, dir)
	if err := again.PromoteVersion("m", 3, prod); err != nil {
		t.Fatalf("promotion after clearing the gate: %v", err)
	}
	if stageOf(t, again, "m", 2) != arch || stageOf(t, again, "m", 3) != prod {
		t.Fatal("stages after promotion without a gate are wrong")
	}

	// The export keeps its published determinism with a gate configured.
	if err := again.SetPromotionGate("m", "score", 0.7); err != nil {
		t.Fatal(err)
	}
	first, err := again.ExportJSON()
	if err != nil {
		t.Fatal(err)
	}
	second, err := again.ExportJSON()
	if err != nil || !bytes.Equal(first, second) {
		t.Fatalf("export is not repeatable: %v", err)
	}
	exported, err := openRegistry(t, dir).ExportJSON()
	if err != nil || !bytes.Equal(first, exported) {
		t.Fatalf("export changed across reopen: %v\n%s\n%s", err, first, exported)
	}

	// Deleting a model drops its gate; the same name registered again is ungated.
	if err := again.DeleteModel("m"); err != nil {
		t.Fatal(err)
	}
	if err := again.RegisterModel("m", "sklearn", "reborn", nil); err != nil {
		t.Fatal(err)
	}
	if _, err := again.CreateVersion("m", nil, nil, nil); err != nil {
		t.Fatal(err)
	}
	if err := again.PromoteVersion("m", 1, stg); err != nil {
		t.Fatal(err)
	}
	if err := again.PromoteVersion("m", 1, prod); err != nil {
		t.Fatalf("re-registered model inherited the old gate: %v", err)
	}
	fresh := openRegistry(t, dir)
	if _, err := fresh.CreateVersion("m", nil, nil, nil); err != nil {
		t.Fatal(err)
	}
	if err := fresh.PromoteVersion("m", 2, stg); err != nil {
		t.Fatal(err)
	}
	if err := fresh.PromoteVersion("m", 2, prod); err != nil {
		t.Fatalf("re-registered model inherited the old gate after reopen: %v", err)
	}
}
GO
# The package timing is dropped so failure output is identical across candidate trees.
go test -count=1 "$work" 2>&1 | sed -E 's/^(ok|FAIL)([[:space:]]+[^[:space:]]+)[[:space:]]+[0-9.]+s$/\1\2/'
