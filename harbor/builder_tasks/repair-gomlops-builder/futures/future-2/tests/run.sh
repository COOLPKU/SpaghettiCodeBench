#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the module is repair-gomlops.
export GOTOOLCHAIN=local
export GO111MODULE=on
export GOPROXY=off
# Fixed scratch name: failure output is then identical across candidate trees.
work=./gomlops_future2_check
rm -rf "$work"
mkdir -p "$work"
trap 'rm -rf "$work"' EXIT
cat >"$work/behavior_test.go" <<'GO'
package behavior_test

import (
	"io/fs"
	"math"
	"os"
	"path/filepath"
	"reflect"
	"testing"

	"repair-gomlops/internal/experiment"
	"repair-gomlops/internal/registry"
)

var invalidNames = []string{
	"",
	" leading",
	"trailing ",
	"\ttabbed",
	"line\nbreak",
	"nul\x00byte",
	"del\x7fchar",
	"escape\x1bseq",
	"nbsp\u00a0",
	"\u2003em-space",
	"   ",
}

var validNames = []string{
	"iris",
	"my model",
	"résumé-模型",
	"a:b,c",
	"x.y_z-1",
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

// num reads a numeric parameter value whatever numeric type the record uses.
func num(v any) float64 {
	switch x := v.(type) {
	case float64:
		return x
	case float32:
		return float64(x)
	case int:
		return float64(x)
	case int64:
		return float64(x)
	}
	return math.NaN()
}

func newRegistry(t *testing.T, dir string) *registry.Registry {
	t.Helper()
	reg, err := registry.NewRegistry(dir)
	if err != nil {
		t.Fatalf("NewRegistry: %v", err)
	}
	return reg
}

func newTracker(t *testing.T, dir string) *experiment.Tracker {
	t.Helper()
	tracker, err := experiment.NewTracker(dir)
	if err != nil {
		t.Fatalf("NewTracker: %v", err)
	}
	return tracker
}

func seededRegistry(t *testing.T, dir string) *registry.Registry {
	t.Helper()
	reg := newRegistry(t, dir)
	if err := reg.RegisterModel("m", "sklearn", "demo", []string{"tab"}); err != nil {
		t.Fatal(err)
	}
	if _, err := reg.CreateVersion("m", map[string]float64{"score": 1}, []string{"a"}, map[string]any{"k": "v"}); err != nil {
		t.Fatal(err)
	}
	return reg
}

func seededTracker(t *testing.T, dir string) *experiment.Tracker {
	t.Helper()
	tracker := newTracker(t, dir)
	if _, err := tracker.CreateExperiment("e"); err != nil {
		t.Fatal(err)
	}
	if _, err := tracker.LogRunPayload("e", map[string]float64{"lr": 0.1}, map[string]float64{"x": 1}, map[string]string{"env": "dev"}); err != nil {
		t.Fatal(err)
	}
	return tracker
}

type registryEntry struct {
	name  string
	apply func(reg *registry.Registry, name string) error
	// check proves a valid spelling was stored under that name.
	check func(t *testing.T, reg *registry.Registry, name string)
}

var registryEntries = []registryEntry{
	{
		"RegisterModel name",
		func(reg *registry.Registry, name string) error {
			return reg.RegisterModel(name, "fw", "desc", nil)
		},
		func(t *testing.T, reg *registry.Registry, name string) {
			if model, err := reg.GetModel(name); err != nil || model.Name != name {
				t.Fatalf("GetModel(%q): %+v %v", name, model, err)
			}
		},
	},
	{
		"CreateVersion metric key",
		func(reg *registry.Registry, name string) error {
			_, err := reg.CreateVersion("m", map[string]float64{"score": 2, name: 3}, nil, nil)
			return err
		},
		func(t *testing.T, reg *registry.Registry, name string) {
			versions, err := reg.ListVersions("m", "")
			if err != nil {
				t.Fatal(err)
			}
			for _, version := range versions {
				if version.Number > 1 && version.Metrics[name] == 3 {
					return
				}
			}
			t.Fatalf("metric %q was not stored: %+v", name, versions)
		},
	},
	{
		"UpdateVersionMetrics key",
		func(reg *registry.Registry, name string) error {
			_, err := reg.UpdateVersionMetrics("m", 1, map[string]float64{"score": 5, name: 4})
			return err
		},
		func(t *testing.T, reg *registry.Registry, name string) {
			version, err := reg.GetVersion("m", 1)
			if err != nil || version.Metrics[name] != 4 {
				t.Fatalf("metric %q was not stored: %+v %v", name, version, err)
			}
		},
	},
}

func TestRegistryRejectsInvalidNames(t *testing.T) {
	for _, entry := range registryEntries {
		t.Run(entry.name, func(t *testing.T) {
			for _, bad := range invalidNames {
				dir := t.TempDir()
				reg := seededRegistry(t, dir)
				modelBefore, err := reg.GetModel("m")
				if err != nil {
					t.Fatal(err)
				}
				files := snapshotFiles(t, dir)
				if err := entry.apply(reg, bad); err == nil {
					t.Fatalf("invalid name %q accepted", bad)
				}
				if !reflect.DeepEqual(files, snapshotFiles(t, dir)) {
					t.Fatalf("name %q: rejected call changed files in the data directory", bad)
				}
				modelAfter, err := reg.GetModel("m")
				if err != nil || !reflect.DeepEqual(modelBefore, modelAfter) {
					t.Fatalf("name %q: rejected call changed state: %+v vs %+v (%v)", bad, modelBefore, modelAfter, err)
				}
				if _, err := reg.GetModel(bad); err == nil {
					t.Fatalf("model %q exists after rejected call", bad)
				}
				// Version numbering is not consumed by a rejected call.
				next, err := reg.CreateVersion("m", nil, nil, nil)
				if err != nil || next.Number != 2 {
					t.Fatalf("name %q: numbering after rejected call: %+v %v", bad, next, err)
				}
				// A fresh registry sees exactly the same state.
				reopened := newRegistry(t, dir)
				persisted, err := reopened.GetModel("m")
				if err != nil || len(persisted.Versions) != 2 {
					t.Fatalf("name %q: reopen: %+v %v", bad, persisted, err)
				}
			}
		})
	}
}

func TestRegistryAcceptsValidNames(t *testing.T) {
	for _, entry := range registryEntries {
		t.Run(entry.name, func(t *testing.T) {
			for _, good := range validNames {
				dir := t.TempDir()
				reg := seededRegistry(t, dir)
				if err := entry.apply(reg, good); err != nil {
					t.Fatalf("valid name %q rejected: %v", good, err)
				}
				entry.check(t, reg, good)
				entry.check(t, newRegistry(t, dir), good)
			}
		})
	}
}

func TestRegistryPublishedBehaviorAtTheSameCallSites(t *testing.T) {
	dir := t.TempDir()
	reg := seededRegistry(t, dir)
	if err := reg.RegisterModel("m", "other", "again", nil); err == nil {
		t.Fatal("duplicate model accepted")
	}
	if err := reg.RegisterModel("", "fw", "d", nil); err == nil {
		t.Fatal("empty model name accepted")
	}
	// Only names are restricted: framework, description, tags and tag values are free-form.
	if err := reg.RegisterModel("free-form", "framework", " spaced description ", []string{" padded ", "tab\t"}); err != nil {
		t.Fatalf("free-form attributes rejected: %v", err)
	}
	if _, err := reg.CreateVersion("m", nil, []string{" x ", "\ty"}, map[string]any{" key ": " value "}); err != nil {
		t.Fatalf("free-form tags and config rejected: %v", err)
	}
	if _, err := reg.CreateVersion("missing", map[string]float64{"ok": 1}, nil, nil); err == nil {
		t.Fatal("unknown model accepted by CreateVersion")
	}
	if _, err := reg.UpdateVersionMetrics("m", 99, map[string]float64{"ok": 1}); err == nil {
		t.Fatal("unknown version accepted")
	}
	if _, err := reg.UpdateVersionMetrics("m", 1, map[string]float64{"ok": math.Inf(1)}); err == nil {
		t.Fatal("non-finite patch accepted")
	}
	before, _ := reg.GetVersion("m", 1)
	if _, err := reg.UpdateVersionMetrics("m", 1, map[string]float64{"fine": 9, "bad\nkey": 1}); err == nil {
		t.Fatal("patch with one invalid key accepted")
	}
	after, _ := reg.GetVersion("m", 1)
	if !reflect.DeepEqual(before, after) {
		t.Fatalf("partial patch applied: %+v vs %+v", before, after)
	}
	merged, err := reg.UpdateVersionMetrics("m", 1, map[string]float64{"fine": 9})
	if err != nil || merged.Metrics["fine"] != 9 || merged.Metrics["score"] != 1 {
		t.Fatalf("valid patch: %+v %v", merged, err)
	}
	if _, err := reg.GetModel(""); err == nil {
		t.Fatal("lookup of an empty name succeeded")
	}
	exported, err := reg.ExportJSON()
	if err != nil || len(exported) == 0 {
		t.Fatalf("ExportJSON: %q %v", exported, err)
	}
}

type trackerEntry struct {
	name  string
	apply func(tracker *experiment.Tracker, name string) error
	check func(t *testing.T, tracker *experiment.Tracker, name string)
}

var trackerEntries = []trackerEntry{
	{
		"CreateExperiment name",
		func(tracker *experiment.Tracker, name string) error {
			_, err := tracker.CreateExperiment(name)
			return err
		},
		func(t *testing.T, tracker *experiment.Tracker, name string) {
			if got, err := tracker.GetExperiment(name); err != nil || got.Name != name {
				t.Fatalf("GetExperiment(%q): %+v %v", name, got, err)
			}
		},
	},
	{
		"LogRunPayload parameter key",
		func(tracker *experiment.Tracker, name string) error {
			_, err := tracker.LogRunPayload("e", map[string]float64{name: 2}, nil, nil)
			return err
		},
		func(t *testing.T, tracker *experiment.Tracker, name string) {
			run, err := tracker.GetRun("e", "run_2")
			if err != nil || num(run.Parameters[name]) != 2 {
				t.Fatalf("parameter %q: %+v %v", name, run, err)
			}
		},
	},
	{
		"LogRunPayload metric key",
		func(tracker *experiment.Tracker, name string) error {
			_, err := tracker.LogRunPayload("e", map[string]float64{"lr": 1}, map[string]float64{"x": 1, name: 2}, nil)
			return err
		},
		func(t *testing.T, tracker *experiment.Tracker, name string) {
			run, err := tracker.GetRun("e", "run_2")
			if err != nil || run.Metrics[name] != 2 {
				t.Fatalf("metric %q: %+v %v", name, run, err)
			}
		},
	},
	{
		"LogRunPayload tag key",
		func(tracker *experiment.Tracker, name string) error {
			_, err := tracker.LogRunPayload("e", nil, nil, map[string]string{name: "v"})
			return err
		},
		func(t *testing.T, tracker *experiment.Tracker, name string) {
			run, err := tracker.GetRun("e", "run_2")
			if err != nil || run.Tags[name] != "v" {
				t.Fatalf("tag %q: %+v %v", name, run, err)
			}
		},
	},
	{
		"UpdateRunParameters key",
		func(tracker *experiment.Tracker, name string) error {
			_, err := tracker.UpdateRunParameters("e", "run_1", map[string]float64{"lr": 0.5, name: 3})
			return err
		},
		func(t *testing.T, tracker *experiment.Tracker, name string) {
			run, err := tracker.GetRun("e", "run_1")
			if err != nil || num(run.Parameters[name]) != 3 || num(run.Parameters["lr"]) != 0.5 {
				t.Fatalf("parameter %q: %+v %v", name, run, err)
			}
		},
	},
	{
		"ReplaceRunTags key",
		func(tracker *experiment.Tracker, name string) error {
			_, err := tracker.ReplaceRunTags("e", "run_1", map[string]string{"env": "prod", name: "v"})
			return err
		},
		func(t *testing.T, tracker *experiment.Tracker, name string) {
			run, err := tracker.GetRun("e", "run_1")
			if err != nil || run.Tags[name] != "v" || run.Tags["env"] != "prod" {
				t.Fatalf("tag %q: %+v %v", name, run, err)
			}
		},
	},
}

func TestTrackerRejectsInvalidNames(t *testing.T) {
	for _, entry := range trackerEntries {
		t.Run(entry.name, func(t *testing.T) {
			for _, bad := range invalidNames {
				dir := t.TempDir()
				tracker := seededTracker(t, dir)
				before, err := tracker.GetExperiment("e")
				if err != nil {
					t.Fatal(err)
				}
				files := snapshotFiles(t, dir)
				if err := entry.apply(tracker, bad); err == nil {
					t.Fatalf("invalid name %q accepted", bad)
				}
				if !reflect.DeepEqual(files, snapshotFiles(t, dir)) {
					t.Fatalf("name %q: rejected call changed files in the data directory", bad)
				}
				after, err := tracker.GetExperiment("e")
				if err != nil || !reflect.DeepEqual(before, after) {
					t.Fatalf("name %q: rejected call changed state: %+v vs %+v (%v)", bad, before, after, err)
				}
				if _, err := tracker.GetExperiment(bad); err == nil {
					t.Fatalf("experiment %q exists after rejected call", bad)
				}
				// The global run counter is not consumed by a rejected call.
				next, err := tracker.LogRun("e")
				if err != nil || next.ID != "run_2" {
					t.Fatalf("name %q: run identifier after rejected call: %+v %v", bad, next, err)
				}
				reopened := newTracker(t, dir)
				persisted, err := reopened.GetExperiment("e")
				if err != nil || len(persisted.Runs) != 2 {
					t.Fatalf("name %q: reopen: %+v %v", bad, persisted, err)
				}
			}
		})
	}
}

func TestTrackerAcceptsValidNames(t *testing.T) {
	for _, entry := range trackerEntries {
		t.Run(entry.name, func(t *testing.T) {
			for _, good := range validNames {
				dir := t.TempDir()
				tracker := seededTracker(t, dir)
				if err := entry.apply(tracker, good); err != nil {
					t.Fatalf("valid name %q rejected: %v", good, err)
				}
				entry.check(t, tracker, good)
				entry.check(t, newTracker(t, dir), good)
			}
		})
	}
}

func TestTrackerPublishedBehaviorAtTheSameCallSites(t *testing.T) {
	dir := t.TempDir()
	tracker := seededTracker(t, dir)
	if _, err := tracker.CreateExperiment("e"); err == nil {
		t.Fatal("duplicate experiment accepted")
	}
	if _, err := tracker.CreateExperiment(""); err == nil {
		t.Fatal("empty experiment name accepted")
	}
	// Tag values and metric values are not names.
	if _, err := tracker.LogRunPayload("e", nil, nil, map[string]string{"note": "  padded\tvalue "}); err != nil {
		t.Fatalf("free-form tag values rejected: %v", err)
	}
	if _, err := tracker.LogRunPayload("missing", map[string]float64{"ok": 1}, nil, nil); err == nil {
		t.Fatal("unknown experiment accepted")
	}
	if _, err := tracker.UpdateRunParameters("e", "run_404", map[string]float64{"ok": 1}); err == nil {
		t.Fatal("unknown run accepted")
	}
	if _, err := tracker.UpdateRunParameters("e", "run_1", map[string]float64{"ok": math.NaN()}); err == nil {
		t.Fatal("non-finite parameter accepted")
	}
	if run, err := tracker.UpdateRunParameters("e", "run_1", nil); err != nil || num(run.Parameters["lr"]) != 0.1 {
		t.Fatalf("nil patch must stay a no-op: %+v %v", run, err)
	}
	before, _ := tracker.GetRun("e", "run_1")
	if _, err := tracker.UpdateRunParameters("e", "run_1", map[string]float64{"fine": 1, " bad": 2}); err == nil {
		t.Fatal("patch with one invalid key accepted")
	}
	if _, err := tracker.ReplaceRunTags("e", "run_1", map[string]string{"fine": "v", "bad\x00": "v"}); err == nil {
		t.Fatal("tag replacement with one invalid key accepted")
	}
	after, _ := tracker.GetRun("e", "run_1")
	if !reflect.DeepEqual(before, after) {
		t.Fatalf("partial application: %+v vs %+v", before, after)
	}
	if run, err := tracker.ReplaceRunTags("e", "run_1", nil); err != nil || len(run.Tags) != 0 {
		t.Fatalf("nil tags must clear: %+v %v", run, err)
	}
	csv, err := tracker.ExportRunsCSV("e", experiment.Query{})
	if err != nil || len(csv) == 0 {
		t.Fatalf("ExportRunsCSV: %q %v", csv, err)
	}
}
GO
# The package timing is dropped so failure output is identical across candidate trees.
go test -count=1 "$work" 2>&1 | sed -E 's/^(ok|FAIL)([[:space:]]+[^[:space:]]+)[[:space:]]+[0-9.]+s$/\1\2/'
