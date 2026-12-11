#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the module is repair-gomlops.
export GOTOOLCHAIN=local
export GO111MODULE=on
export GOPROXY=off
# Fixed scratch name: failure output is then identical across candidate trees.
work=./gomlops_future1_check
rm -rf "$work"
mkdir -p "$work"
trap 'rm -rf "$work"' EXIT
cat >"$work/behavior_test.go" <<'GO'
package behavior_test

import (
	"bytes"
	"encoding/json"
	"io/fs"
	"math"
	"os"
	"path/filepath"
	"reflect"
	"testing"

	"repair-gomlops/internal/experiment"
)

func openTracker(t *testing.T, dir string) *experiment.Tracker {
	t.Helper()
	tracker, err := experiment.NewTracker(dir)
	if err != nil {
		t.Fatalf("NewTracker: %v", err)
	}
	return tracker
}

// seed creates alpha (run_1..run_3) and beta (run_4).
func seed(t *testing.T, dir string) *experiment.Tracker {
	t.Helper()
	tracker := openTracker(t, dir)
	for _, name := range []string{"alpha", "beta"} {
		if _, err := tracker.CreateExperiment(name); err != nil {
			t.Fatal(err)
		}
	}
	payloads := []struct {
		params  map[string]float64
		metrics map[string]float64
		tags    map[string]string
	}{
		{map[string]float64{"lr": 0.1}, map[string]float64{"x": 1, "y": 7}, map[string]string{"env": "dev"}},
		{map[string]float64{"lr": 0.2}, map[string]float64{"x": 3}, map[string]string{"env": "prod"}},
		{nil, map[string]float64{"x": 5}, nil},
	}
	for _, p := range payloads {
		if _, err := tracker.LogRunPayload("alpha", p.params, p.metrics, p.tags); err != nil {
			t.Fatal(err)
		}
	}
	if _, err := tracker.LogRunPayload("beta", nil, map[string]float64{"x": 9}, nil); err != nil {
		t.Fatal(err)
	}
	return tracker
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

// sameRunPayload compares everything except the Frozen flag.
func sameRunPayload(t *testing.T, label string, got, want experiment.Run) {
	t.Helper()
	got.Frozen, want.Frozen = false, false
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("%s: payload changed: %+v vs %+v", label, got, want)
	}
}

func mustRun(t *testing.T, tracker *experiment.Tracker, name, id string) experiment.Run {
	t.Helper()
	run, err := tracker.GetRun(name, id)
	if err != nil {
		t.Fatalf("GetRun(%s, %s): %v", name, id, err)
	}
	return run
}

func exportRecords(t *testing.T, tracker *experiment.Tracker, query experiment.Query) []map[string]any {
	t.Helper()
	data, err := tracker.ExportRunsJSON("alpha", query)
	if err != nil {
		t.Fatalf("ExportRunsJSON: %v", err)
	}
	var records []map[string]any
	if err := json.Unmarshal(data, &records); err != nil {
		t.Fatalf("export is not a JSON array of objects: %v: %s", err, data)
	}
	return records
}

func TestFreezeIsVisibleThroughEveryReadPath(t *testing.T) {
	dir := t.TempDir()
	tracker := seed(t, dir)
	before := mustRun(t, tracker, "alpha", "run_2")
	csvBefore, err := tracker.ExportRunsCSV("alpha", experiment.Query{})
	if err != nil {
		t.Fatal(err)
	}
	aggBefore, err := tracker.AggregateMetric("alpha", "x")
	if err != nil {
		t.Fatal(err)
	}
	if before.Frozen {
		t.Fatal("new run must not be frozen")
	}

	frozen, err := tracker.FreezeRun("alpha", "run_2")
	if err != nil {
		t.Fatalf("FreezeRun: %v", err)
	}
	if !frozen.Frozen {
		t.Fatalf("returned run is not frozen: %+v", frozen)
	}
	sameRunPayload(t, "FreezeRun result", frozen, before)
	frozen.Metrics["x"] = 99
	frozen.Tags["env"] = "mutated"

	flags := func(runs []experiment.Run) map[string]bool {
		out := map[string]bool{}
		for _, run := range runs {
			out[run.ID] = run.Frozen
		}
		return out
	}
	wantFlags := map[string]bool{"run_1": false, "run_2": true, "run_3": false}
	if got := mustRun(t, tracker, "alpha", "run_2"); !got.Frozen || got.Metrics["x"] != 3 || got.Tags["env"] != "prod" {
		t.Fatalf("GetRun after freeze: %+v", got)
	}
	if got := mustRun(t, tracker, "alpha", "run_1"); got.Frozen {
		t.Fatalf("neighbour frozen: %+v", got)
	}
	if got := mustRun(t, tracker, "beta", "run_4"); got.Frozen {
		t.Fatalf("other experiment frozen: %+v", got)
	}
	snapshot, err := tracker.GetExperiment("alpha")
	if err != nil || !reflect.DeepEqual(flags(snapshot.Runs), wantFlags) {
		t.Fatalf("GetExperiment flags: %+v %v", flags(snapshot.Runs), err)
	}
	queried, err := tracker.QueryRuns("alpha", experiment.Query{})
	if err != nil || !reflect.DeepEqual(flags(queried), wantFlags) {
		t.Fatalf("QueryRuns flags: %+v %v", flags(queried), err)
	}
	filtered, err := tracker.QueryRuns("alpha", experiment.Query{Tags: map[string]string{"env": "prod"}})
	if err != nil || len(filtered) != 1 || filtered[0].ID != "run_2" || !filtered[0].Frozen {
		t.Fatalf("filtered QueryRuns: %+v %v", filtered, err)
	}

	records := exportRecords(t, tracker, experiment.Query{})
	if len(records) != 3 {
		t.Fatalf("export size: %v", records)
	}
	// Records follow stored order, so run_2 is the second record.
	for index, record := range records {
		value, present := record["frozen"]
		if index == 1 {
			if value != true {
				t.Fatalf("frozen run exports frozen=%v present=%v: %v", value, present, record)
			}
		} else if present {
			t.Fatalf("unfrozen record %d must not carry a frozen key: %v", index, record)
		}
	}
	csvAfter, err := tracker.ExportRunsCSV("alpha", experiment.Query{})
	if err != nil || !bytes.Equal(csvBefore, csvAfter) {
		t.Fatalf("CSV export changed by freezing: %q vs %q (%v)", csvBefore, csvAfter, err)
	}
	aggAfter, err := tracker.AggregateMetric("alpha", "x")
	if err != nil || !reflect.DeepEqual(aggBefore, aggAfter) {
		t.Fatalf("aggregation changed by freezing: %+v vs %+v (%v)", aggBefore, aggAfter, err)
	}

	// Freezing again is a successful no-op that writes nothing.
	files := snapshotFiles(t, dir)
	again, err := tracker.FreezeRun("alpha", "run_2")
	if err != nil || !again.Frozen {
		t.Fatalf("second FreezeRun: %+v %v", again, err)
	}
	if !reflect.DeepEqual(files, snapshotFiles(t, dir)) {
		t.Fatal("re-freezing changed files")
	}

	// A fresh run after freezing still gets the next global identifier.
	next, err := tracker.LogRun("alpha")
	if err != nil || next.ID != "run_5" || next.Frozen {
		t.Fatalf("LogRun after freeze: %+v %v", next, err)
	}
}

func TestFrozenRunRejectsEveryMutation(t *testing.T) {
	type op struct {
		name string
		call func(*experiment.Tracker, string, string) error
		// unfrozenOK is whether the same call succeeds on an unfrozen run_1.
		unfrozenOK bool
	}
	ops := []op{
		{"UpdateRunParameters with values", func(tr *experiment.Tracker, name, id string) error {
			_, err := tr.UpdateRunParameters(name, id, map[string]float64{"lr": 9, "new": 1})
			return err
		}, true},
		{"UpdateRunParameters with empty patch", func(tr *experiment.Tracker, name, id string) error {
			_, err := tr.UpdateRunParameters(name, id, map[string]float64{})
			return err
		}, true},
		{"UpdateRunParameters with nil patch", func(tr *experiment.Tracker, name, id string) error {
			_, err := tr.UpdateRunParameters(name, id, nil)
			return err
		}, true},
		{"ReplaceRunTags with tags", func(tr *experiment.Tracker, name, id string) error {
			_, err := tr.ReplaceRunTags(name, id, map[string]string{"env": "changed"})
			return err
		}, true},
		{"ReplaceRunTags with nil", func(tr *experiment.Tracker, name, id string) error {
			_, err := tr.ReplaceRunTags(name, id, nil)
			return err
		}, true},
		{"RemoveRunMetric existing", func(tr *experiment.Tracker, name, id string) error {
			_, err := tr.RemoveRunMetric(name, id, "x")
			return err
		}, true},
		{"RemoveRunMetric absent", func(tr *experiment.Tracker, name, id string) error {
			_, err := tr.RemoveRunMetric(name, id, "never-logged")
			return err
		}, false},
		{"DeleteRun", func(tr *experiment.Tracker, name, id string) error {
			return tr.DeleteRun(name, id)
		}, true},
	}
	for _, tc := range ops {
		t.Run(tc.name, func(t *testing.T) {
			dir := t.TempDir()
			tracker := seed(t, dir)
			if _, err := tracker.FreezeRun("alpha", "run_2"); err != nil {
				t.Fatal(err)
			}
			filesBefore := snapshotFiles(t, dir)
			experimentBefore, err := tracker.GetExperiment("alpha")
			if err != nil {
				t.Fatal(err)
			}
			if err := tc.call(tracker, "alpha", "run_2"); err == nil {
				t.Fatal("mutation of a frozen run was accepted")
			}
			if !reflect.DeepEqual(filesBefore, snapshotFiles(t, dir)) {
				t.Fatal("rejected mutation changed files in the data directory")
			}
			experimentAfter, err := tracker.GetExperiment("alpha")
			if err != nil || !reflect.DeepEqual(experimentBefore, experimentAfter) {
				t.Fatalf("rejected mutation changed state: %+v vs %+v (%v)", experimentBefore, experimentAfter, err)
			}

			// The published unknown-target errors are unchanged.
			if err := tc.call(tracker, "missing", "run_2"); err == nil {
				t.Fatal("unknown experiment accepted")
			}
			if err := tc.call(tracker, "alpha", "run_404"); err == nil {
				t.Fatal("unknown run accepted")
			}

			// The same call on an unfrozen sibling keeps its published behavior.
			err = tc.call(tracker, "alpha", "run_1")
			if tc.unfrozenOK && err != nil {
				t.Fatalf("unfrozen run rejected: %v", err)
			}
			if !tc.unfrozenOK && err == nil {
				t.Fatal("unfrozen run accepted an invalid call")
			}

			// The frozen run itself is intact after everything above.
			got := mustRun(t, tracker, "alpha", "run_2")
			if !got.Frozen || got.Metrics["x"] != 3 || num(got.Parameters["lr"]) != 0.2 || got.Tags["env"] != "prod" {
				t.Fatalf("frozen run changed: %+v", got)
			}
		})
	}

	t.Run("published behavior of unfrozen runs", func(t *testing.T) {
		tracker := seed(t, t.TempDir())
		if _, err := tracker.FreezeRun("alpha", "run_2"); err != nil {
			t.Fatal(err)
		}
		if _, err := tracker.UpdateRunParameters("alpha", "run_1", map[string]float64{"lr": 0.5}); err != nil {
			t.Fatal(err)
		}
		if _, err := tracker.UpdateRunParameters("alpha", "run_1", map[string]float64{"lr": nan()}); err == nil {
			t.Fatal("non-finite parameter accepted")
		}
		run := mustRun(t, tracker, "alpha", "run_1")
		if num(run.Parameters["lr"]) != 0.5 || run.Metrics["y"] != 7 {
			t.Fatalf("unfrozen update: %+v", run)
		}
		if err := tracker.DeleteRun("alpha", "run_3"); err != nil {
			t.Fatal(err)
		}
		snapshot, _ := tracker.GetExperiment("alpha")
		if len(snapshot.Runs) != 2 || snapshot.Runs[0].ID != "run_1" || snapshot.Runs[1].ID != "run_2" || !snapshot.Runs[1].Frozen {
			t.Fatalf("delete of unfrozen run: %+v", snapshot)
		}
		next, err := tracker.LogRun("alpha")
		if err != nil || next.ID != "run_5" {
			t.Fatalf("counter after delete: %+v %v", next, err)
		}
	})
}

func nan() float64 {
	zero := 0.0
	return zero / zero
}

func TestFreezeErrorsAndPersistence(t *testing.T) {
	dir := t.TempDir()
	tracker := seed(t, dir)
	files := snapshotFiles(t, dir)
	for _, target := range []struct{ name, id string }{{"missing", "run_1"}, {"alpha", "run_404"}, {"alpha", ""}, {"beta", "run_1"}} {
		if _, err := tracker.FreezeRun(target.name, target.id); err == nil {
			t.Fatalf("FreezeRun(%q, %q) accepted", target.name, target.id)
		}
	}
	if !reflect.DeepEqual(files, snapshotFiles(t, dir)) {
		t.Fatal("rejected FreezeRun changed files")
	}

	if _, err := tracker.FreezeRun("alpha", "run_1"); err != nil {
		t.Fatal(err)
	}
	if _, err := tracker.FreezeRun("beta", "run_4"); err != nil {
		t.Fatal(err)
	}

	reopened := openTracker(t, dir)
	if got := mustRun(t, reopened, "alpha", "run_1"); !got.Frozen || got.Metrics["y"] != 7 {
		t.Fatalf("reopen lost frozen flag: %+v", got)
	}
	if got := mustRun(t, reopened, "alpha", "run_2"); got.Frozen {
		t.Fatalf("reopen froze a sibling: %+v", got)
	}
	reloaded := exportRecords(t, reopened, experiment.Query{})
	if len(reloaded) != 3 || reloaded[0]["frozen"] != true || reloaded[1]["frozen"] != nil || reloaded[2]["frozen"] != nil {
		t.Fatalf("export after reopen: %v", reloaded)
	}
	if _, err := reopened.ReplaceRunTags("alpha", "run_1", map[string]string{"a": "b"}); err == nil {
		t.Fatal("reopened tracker allowed a mutation of a frozen run")
	}
	if err := reopened.DeleteRun("beta", "run_4"); err == nil {
		t.Fatal("reopened tracker allowed deleting a frozen run")
	}
	if next, err := reopened.LogRun("alpha"); err != nil || next.ID != "run_5" {
		t.Fatalf("counter after reopen: %+v %v", next, err)
	}

	// Experiment deletion is not a run mutation: it still removes frozen runs.
	if err := reopened.DeleteExperiment("beta"); err != nil {
		t.Fatalf("DeleteExperiment with a frozen run: %v", err)
	}
	if _, err := reopened.GetExperiment("beta"); err == nil {
		t.Fatal("deleted experiment still resolvable")
	}
	again := openTracker(t, dir)
	if _, err := again.GetExperiment("beta"); err == nil {
		t.Fatal("deleted experiment came back after reopen")
	}
	if got := mustRun(t, again, "alpha", "run_1"); !got.Frozen {
		t.Fatalf("alpha lost its frozen run: %+v", got)
	}
}
GO
# The package timing is dropped so failure output is identical across candidate trees.
go test -count=1 "$work" 2>&1 | sed -E 's/^(ok|FAIL)([[:space:]]+[^[:space:]]+)[[:space:]]+[0-9.]+s$/\1\2/'
