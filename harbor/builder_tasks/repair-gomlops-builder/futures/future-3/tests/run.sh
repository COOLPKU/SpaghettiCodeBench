#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the module is repair-gomlops.
export GOTOOLCHAIN=local
export GO111MODULE=on
export GOPROXY=off
# Fixed scratch name: failure output is then identical across candidate trees.
work=./gomlops_future3_check
rm -rf "$work"
mkdir -p "$work"
trap 'rm -rf "$work"' EXIT
cat >"$work/behavior_test.go" <<'GO'
package behavior_test

import (
	"bytes"
	"encoding/json"
	"io/fs"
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

func change(from, to registry.Stage, automatic bool) registry.StageChange {
	return registry.StageChange{From: from, To: to, Automatic: automatic}
}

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

// seed registers model m with four development versions plus a second model a.
func seed(t *testing.T, dir string) *registry.Registry {
	t.Helper()
	reg := openRegistry(t, dir)
	for _, name := range []string{"m", "a"} {
		if err := reg.RegisterModel(name, "sklearn", "demo", []string{"tab"}); err != nil {
			t.Fatal(err)
		}
	}
	for i := 1; i <= 4; i++ {
		metrics := map[string]float64{"score": float64(i) / 10}
		if _, err := reg.CreateVersion("m", metrics, []string{"t"}, map[string]any{"depth": i}); err != nil {
			t.Fatal(err)
		}
	}
	if _, err := reg.CreateVersion("a", map[string]float64{"score": 0.5}, nil, nil); err != nil {
		t.Fatal(err)
	}
	return reg
}

// histories reads StageHistory for versions 1..4 of model m.
func histories(t *testing.T, reg *registry.Registry) map[int][]registry.StageChange {
	t.Helper()
	out := map[int][]registry.StageChange{}
	for number := 1; number <= 4; number++ {
		history, err := reg.StageHistory("m", number)
		if err != nil {
			t.Fatalf("StageHistory(m, %d): %v", number, err)
		}
		if history == nil {
			t.Fatalf("StageHistory(m, %d) returned a nil slice", number)
		}
		out[number] = history
	}
	return out
}

func sameHistories(t *testing.T, label string, got, want map[int][]registry.StageChange) {
	t.Helper()
	for number := 1; number <= 4; number++ {
		g, w := got[number], want[number]
		if len(g) == 0 && len(w) == 0 {
			continue
		}
		if !reflect.DeepEqual(g, w) {
			t.Fatalf("%s: version %d history\n got  %+v\n want %+v", label, number, g, w)
		}
	}
}

type step struct {
	name    string
	version int
	target  registry.Stage
	wantErr bool
	want    map[int][]registry.StageChange
}

func lifecycleSteps() []step {
	h1 := []registry.StageChange{change(dev, stg, false)}
	h1p := append(append([]registry.StageChange{}, h1...), change(stg, prod, false))
	h1a := append(append([]registry.StageChange{}, h1p...), change(prod, arch, true))
	h2 := []registry.StageChange{change(dev, stg, false)}
	h2p := append(append([]registry.StageChange{}, h2...), change(stg, prod, false))
	h2a := append(append([]registry.StageChange{}, h2p...), change(prod, arch, true))
	h3 := []registry.StageChange{change(dev, stg, false)}
	h3p := append(append([]registry.StageChange{}, h3...), change(stg, prod, false))
	return []step{
		{"v1 development to staging", 1, stg, false, map[int][]registry.StageChange{1: h1}},
		{"v1 staging to production", 1, prod, false, map[int][]registry.StageChange{1: h1p}},
		{"v2 development to production is undeclared", 2, prod, true, map[int][]registry.StageChange{1: h1p}},
		{"v1 production to archived is undeclared", 1, arch, true, map[int][]registry.StageChange{1: h1p}},
		{"v2 development to staging", 2, stg, false, map[int][]registry.StageChange{1: h1p, 2: h2}},
		{"v2 to production archives v1 automatically", 2, prod, false, map[int][]registry.StageChange{1: h1a, 2: h2p}},
		{"v1 archived to staging is undeclared", 1, stg, true, map[int][]registry.StageChange{1: h1a, 2: h2p}},
		{"v3 development to staging", 3, stg, false, map[int][]registry.StageChange{1: h1a, 2: h2p, 3: h3}},
		{"v3 to production archives only v2", 3, prod, false, map[int][]registry.StageChange{1: h1a, 2: h2a, 3: h3p}},
		{"unknown target stage", 4, registry.Stage("bogus"), true, map[int][]registry.StageChange{1: h1a, 2: h2a, 3: h3p}},
		{"unknown version", 99, stg, true, map[int][]registry.StageChange{1: h1a, 2: h2a, 3: h3p}},
	}
}

func TestStageHistoryFollowsEveryTransition(t *testing.T) {
	dir := t.TempDir()
	reg := seed(t, dir)
	sameHistories(t, "fresh versions", histories(t, reg), nil)

	for _, tc := range lifecycleSteps() {
		before := snapshotFiles(t, dir)
		err := reg.PromoteVersion("m", tc.version, tc.target)
		if tc.wantErr {
			if err == nil {
				t.Fatalf("%s: accepted", tc.name)
			}
			if !reflect.DeepEqual(before, snapshotFiles(t, dir)) {
				t.Fatalf("%s: rejected promotion changed files", tc.name)
			}
		} else if err != nil {
			t.Fatalf("%s: %v", tc.name, err)
		}
		sameHistories(t, tc.name, histories(t, reg), tc.want)
	}

	// The registry's published stage view agrees with the recorded history.
	wantStages := map[int]registry.Stage{1: arch, 2: arch, 3: prod, 4: dev}
	for number, stage := range wantStages {
		version, err := reg.GetVersion("m", number)
		if err != nil || version.Stage != stage {
			t.Fatalf("version %d stage: %+v %v", number, version, err)
		}
	}
	current, err := reg.GetVersionByStage("m", prod)
	if err != nil || current.Number != 3 {
		t.Fatalf("production version: %+v %v", current, err)
	}

	// Unknown targets of the history query itself.
	if _, err := reg.StageHistory("missing", 1); err == nil {
		t.Fatal("unknown model accepted")
	}
	if _, err := reg.StageHistory("m", 99); err == nil {
		t.Fatal("unknown version accepted")
	}
	// The other model never changed stage.
	if history, err := reg.StageHistory("a", 1); err != nil || len(history) != 0 {
		t.Fatalf("other model history: %+v %v", history, err)
	}
}

func TestStageHistoryIgnoresOtherMutationsAndIsDetached(t *testing.T) {
	dir := t.TempDir()
	reg := seed(t, dir)
	if err := reg.PromoteVersion("m", 1, stg); err != nil {
		t.Fatal(err)
	}
	want := map[int][]registry.StageChange{1: {change(dev, stg, false)}}

	if _, err := reg.UpdateVersionMetrics("m", 1, map[string]float64{"score": 0.99}); err != nil {
		t.Fatal(err)
	}
	if _, err := reg.UpdateVersionTags("m", 1, []string{"z", "y"}); err != nil {
		t.Fatal(err)
	}
	if _, err := reg.UpdateVersionConfig("m", 1, map[string]any{"depth": 9}); err != nil {
		t.Fatal(err)
	}
	created, err := reg.CreateVersion("m", map[string]float64{"score": 1}, nil, nil)
	if err != nil || created.Number != 5 {
		t.Fatalf("CreateVersion: %+v %v", created, err)
	}
	sameHistories(t, "after updates", histories(t, reg), want)
	if history, err := reg.StageHistory("m", 5); err != nil || len(history) != 0 {
		t.Fatalf("new version history: %+v %v", history, err)
	}
	version, err := reg.GetVersion("m", 1)
	if err != nil || version.Stage != stg || version.Metrics["score"] != 0.99 || len(version.Tags) != 2 {
		t.Fatalf("version after updates: %+v %v", version, err)
	}

	got, err := reg.StageHistory("m", 1)
	if err != nil || len(got) != 1 {
		t.Fatalf("history: %+v %v", got, err)
	}
	got[0] = change(arch, dev, true)
	got = append(got, change(arch, arch, true))
	sameHistories(t, "after caller mutation", histories(t, reg), want)
}

func TestStageHistoryPersistsAndExportStaysCanonical(t *testing.T) {
	dir := t.TempDir()
	reg := seed(t, dir)
	for _, tc := range lifecycleSteps() {
		_ = reg.PromoteVersion("m", tc.version, tc.target)
	}
	want := lifecycleSteps()[len(lifecycleSteps())-1].want

	first, err := reg.ExportJSON()
	if err != nil {
		t.Fatal(err)
	}
	second, err := reg.ExportJSON()
	if err != nil || !bytes.Equal(first, second) {
		t.Fatalf("export is not repeatable: %v", err)
	}
	var models []any
	if err := json.Unmarshal(first, &models); err != nil || len(models) != 2 {
		t.Fatalf("export is not a JSON array of the two models: %v %s", err, first)
	}

	reopened := openRegistry(t, dir)
	sameHistories(t, "after reopen", histories(t, reopened), want)
	exported, err := reopened.ExportJSON()
	if err != nil || !bytes.Equal(first, exported) {
		t.Fatalf("export changed across reopen: %v\n%s\n%s", err, first, exported)
	}
	if current, err := reopened.GetVersionByStage("m", prod); err != nil || current.Number != 3 {
		t.Fatalf("production after reopen: %+v %v", current, err)
	}
	next, err := reopened.CreateVersion("m", nil, nil, nil)
	if err != nil || next.Number != 5 {
		t.Fatalf("numbering after reopen: %+v %v", next, err)
	}
	// Histories keep growing after reopen: v4 goes through the whole lifecycle.
	if err := reopened.PromoteVersion("m", 4, stg); err != nil {
		t.Fatal(err)
	}
	if err := reopened.PromoteVersion("m", 4, prod); err != nil {
		t.Fatal(err)
	}
	again := openRegistry(t, dir)
	wantAfter := map[int][]registry.StageChange{
		1: want[1],
		2: want[2],
		3: append(append([]registry.StageChange{}, want[3]...), change(prod, arch, true)),
		4: {change(dev, stg, false), change(stg, prod, false)},
	}
	sameHistories(t, "after continued lifecycle", histories(t, again), wantAfter)

	// Deleting a model removes its history; a re-registered model starts clean.
	if err := again.DeleteModel("m"); err != nil {
		t.Fatal(err)
	}
	if _, err := again.StageHistory("m", 1); err == nil {
		t.Fatal("history of a deleted model is still available")
	}
	if err := again.RegisterModel("m", "sklearn", "reborn", nil); err != nil {
		t.Fatal(err)
	}
	if _, err := again.CreateVersion("m", nil, nil, nil); err != nil {
		t.Fatal(err)
	}
	for _, reg := range []*registry.Registry{again, openRegistry(t, dir)} {
		history, err := reg.StageHistory("m", 1)
		if err != nil || len(history) != 0 {
			t.Fatalf("re-registered model inherited history: %+v %v", history, err)
		}
	}
}
GO
# The package timing is dropped so failure output is identical across candidate trees.
go test -count=1 "$work" 2>&1 | sed -E 's/^(ok|FAIL)([[:space:]]+[^[:space:]]+)[[:space:]]+[0-9.]+s$/\1\2/'
