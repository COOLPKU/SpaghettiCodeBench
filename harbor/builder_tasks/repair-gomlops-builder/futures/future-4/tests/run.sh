#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the module is repair-gomlops.
export GOTOOLCHAIN=local
export GO111MODULE=on
export GOPROXY=off
# Fixed scratch name: failure output is then identical across candidate trees.
work=./gomlops_future4_check
rm -rf "$work"
mkdir -p "$work"
trap 'rm -rf "$work"' EXIT
cat >"$work/behavior_test.go" <<'GO'
package behavior_test

import (
	"encoding/csv"
	"encoding/json"
	"io/fs"
	"math"
	"os"
	"path/filepath"
	"reflect"
	"strings"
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

// seed builds experiment e with run_1..run_5 and archives run_2 and run_4.
//
//	run_1 x=1  w=1 env=prod
//	run_2 x=2  w=1 env=prod   (archived)
//	run_3 x=4  w=2 env=dev
//	run_4 x=10 w=3 env=prod   (archived)
//	run_5 y=3      env=prod
func seed(t *testing.T, dir string) *experiment.Tracker {
	t.Helper()
	tracker := openTracker(t, dir)
	if _, err := tracker.CreateExperiment("e"); err != nil {
		t.Fatal(err)
	}
	rows := []struct {
		metrics map[string]float64
		env     string
	}{
		{map[string]float64{"x": 1, "w": 1}, "prod"},
		{map[string]float64{"x": 2, "w": 1}, "prod"},
		{map[string]float64{"x": 4, "w": 2}, "dev"},
		{map[string]float64{"x": 10, "w": 3}, "prod"},
		{map[string]float64{"y": 3}, "prod"},
	}
	for _, row := range rows {
		if _, err := tracker.LogRunPayload("e", map[string]float64{"lr": 0.1}, row.metrics, map[string]string{"env": row.env}); err != nil {
			t.Fatal(err)
		}
	}
	for _, id := range []string{"run_2", "run_4"} {
		run, err := tracker.ArchiveRun("e", id)
		if err != nil || !run.Archived || run.ID != id {
			t.Fatalf("ArchiveRun(%s): %+v %v", id, run, err)
		}
	}
	return tracker
}

func ids(runs []experiment.Run) []string {
	out := make([]string, 0, len(runs))
	for _, run := range runs {
		out = append(out, run.ID)
	}
	return out
}

func near(a, b float64) bool { return math.Abs(a-b) < 1e-9 }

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

func f(v float64) *float64 { return &v }

func TestAggregationHonorsArchivedRuns(t *testing.T) {
	type expectation struct {
		value float64
		ids   []string
	}
	cases := []struct {
		name    string
		opts    experiment.AggregateOptions
		visible expectation
		all     expectation
	}{
		{"default mean", experiment.AggregateOptions{}, expectation{2.5, []string{"run_1", "run_3"}}, expectation{4.25, []string{"run_1", "run_2", "run_3", "run_4"}}},
		{"mean", experiment.AggregateOptions{Type: "mean"}, expectation{2.5, []string{"run_1", "run_3"}}, expectation{4.25, []string{"run_1", "run_2", "run_3", "run_4"}}},
		{"median", experiment.AggregateOptions{Type: "median"}, expectation{2.5, []string{"run_1", "run_3"}}, expectation{3, []string{"run_1", "run_2", "run_3", "run_4"}}},
		{"p95", experiment.AggregateOptions{Type: "p95"}, expectation{3.85, []string{"run_1", "run_3"}}, expectation{9.1, []string{"run_1", "run_2", "run_3", "run_4"}}},
		{"weighted mean", experiment.AggregateOptions{Type: "weighted_mean", WeightMetric: "w"}, expectation{3, []string{"run_1", "run_3"}}, expectation{41.0 / 7.0, []string{"run_1", "run_2", "run_3", "run_4"}}},
		{"tag filtered mean", experiment.AggregateOptions{TagFilters: map[string]string{"env": "prod"}}, expectation{1, []string{"run_1"}}, expectation{13.0 / 3.0, []string{"run_1", "run_2", "run_4"}}},
	}
	tracker := seed(t, t.TempDir())
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			got, err := tracker.AggregateMetric("e", "x", tc.opts)
			if err != nil || !near(got.Value, tc.visible.value) || got.Count != len(tc.visible.ids) || !reflect.DeepEqual(got.RunIDs, tc.visible.ids) {
				t.Fatalf("default view: %+v %v, want %+v", got, err, tc.visible)
			}
			including := tc.opts
			including.IncludeArchived = true
			got, err = tracker.AggregateMetric("e", "x", including)
			if err != nil || !near(got.Value, tc.all.value) || got.Count != len(tc.all.ids) || !reflect.DeepEqual(got.RunIDs, tc.all.ids) {
				t.Fatalf("IncludeArchived view: %+v %v, want %+v", got, err, tc.all)
			}
		})
	}

	// Published aggregation errors are unchanged.
	if _, err := tracker.AggregateMetric("e", "never-logged"); err == nil {
		t.Fatal("missing metric accepted")
	}
	if _, err := tracker.AggregateMetric("missing", "x"); err == nil {
		t.Fatal("unknown experiment accepted")
	}
	if _, err := tracker.AggregateMetric("e", "x", experiment.AggregateOptions{Type: "mode"}); err == nil {
		t.Fatal("unknown type accepted")
	}
	if _, err := tracker.AggregateMetric("e", "x", experiment.AggregateOptions{Type: "weighted_mean"}); err == nil {
		t.Fatal("weighted mean without a weight metric accepted")
	}

	// A cohort whose observations are all archived is empty by default.
	if _, err := tracker.ArchiveRun("e", "run_1"); err != nil {
		t.Fatal(err)
	}
	if _, err := tracker.ArchiveRun("e", "run_3"); err != nil {
		t.Fatal(err)
	}
	if _, err := tracker.AggregateMetric("e", "x"); err == nil {
		t.Fatal("cohort with only archived observations aggregated by default")
	}
	got, err := tracker.AggregateMetric("e", "x", experiment.AggregateOptions{IncludeArchived: true})
	if err != nil || got.Count != 4 || !near(got.Value, 4.25) {
		t.Fatalf("IncludeArchived on an all-archived cohort: %+v %v", got, err)
	}
}

func TestQueryAndExportsHonorArchivedRuns(t *testing.T) {
	cases := []struct {
		name    string
		query   experiment.Query
		visible []string
		all     []string
	}{
		{"everything", experiment.Query{}, []string{"run_1", "run_3", "run_5"}, []string{"run_1", "run_2", "run_3", "run_4", "run_5"}},
		{"tag filter", experiment.Query{Tags: map[string]string{"env": "prod"}}, []string{"run_1", "run_5"}, []string{"run_1", "run_2", "run_4", "run_5"}},
		{"metric range", experiment.Query{Metric: "x", MinMetric: f(2)}, []string{"run_3"}, []string{"run_2", "run_3", "run_4"}},
		{"parameter range", experiment.Query{Parameter: "lr", MaxParameter: f(1)}, []string{"run_1", "run_3", "run_5"}, []string{"run_1", "run_2", "run_3", "run_4", "run_5"}},
		{"limit counts visible runs only", experiment.Query{Limit: 2}, []string{"run_1", "run_3"}, []string{"run_1", "run_2"}},
		{"limit with tag", experiment.Query{Tags: map[string]string{"env": "prod"}, Limit: 2}, []string{"run_1", "run_5"}, []string{"run_1", "run_2"}},
		{"no match", experiment.Query{Tags: map[string]string{"env": "none"}}, []string{}, []string{}},
	}
	tracker := seed(t, t.TempDir())
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			including := tc.query
			including.IncludeArchived = true
			for _, view := range []struct {
				label string
				query experiment.Query
				want  []string
			}{{"default", tc.query, tc.visible}, {"IncludeArchived", including, tc.all}} {
				runs, err := tracker.QueryRuns("e", view.query)
				if err != nil || runs == nil || !reflect.DeepEqual(ids(runs), view.want) {
					t.Fatalf("QueryRuns %s: %v %v, want %v", view.label, ids(runs), err, view.want)
				}

				data, err := tracker.ExportRunsJSON("e", view.query)
				if err != nil {
					t.Fatalf("ExportRunsJSON %s: %v", view.label, err)
				}
				var records []map[string]any
				if err := json.Unmarshal(data, &records); err != nil || len(records) != len(view.want) {
					t.Fatalf("ExportRunsJSON %s: %v %s", view.label, err, data)
				}
				// Records follow query order; the CSV check below pins identifiers.
				for index, record := range records {
					id := view.want[index]
					archived := id == "run_2" || id == "run_4"
					if value, present := record["archived"]; archived && value != true || !archived && present {
						t.Fatalf("ExportRunsJSON %s: archived key for %s is %v (present=%v)", view.label, id, value, present)
					}
				}

				raw, err := tracker.ExportRunsCSV("e", view.query)
				if err != nil {
					t.Fatalf("ExportRunsCSV %s: %v", view.label, err)
				}
				rows, err := csv.NewReader(strings.NewReader(string(raw))).ReadAll()
				if err != nil || len(rows) != len(view.want)+1 {
					t.Fatalf("ExportRunsCSV %s: %v %q", view.label, err, raw)
				}
				for index, id := range view.want {
					if rows[index+1][0] != id {
						t.Fatalf("ExportRunsCSV %s order: %q", view.label, raw)
					}
				}
				for _, column := range rows[0] {
					if strings.Contains(column, "archived") {
						t.Fatalf("CSV gained an archive column: %q", raw)
					}
				}
			}
		})
	}

	// Published validation of queries is unchanged by the new field.
	if _, err := tracker.QueryRuns("e", experiment.Query{Limit: -1}); err == nil {
		t.Fatal("negative limit accepted")
	}
	if _, err := tracker.QueryRuns("e", experiment.Query{Metric: "x", MinMetric: f(5), MaxMetric: f(1), IncludeArchived: true}); err == nil {
		t.Fatal("inverted bounds accepted")
	}
	if _, err := tracker.QueryRuns("missing", experiment.Query{IncludeArchived: true}); err == nil {
		t.Fatal("unknown experiment accepted")
	}
}

func TestArchivedRunsStayReachableAndRestorable(t *testing.T) {
	dir := t.TempDir()
	tracker := seed(t, dir)

	// Direct reads still see archived runs and flag them.
	run, err := tracker.GetRun("e", "run_2")
	if err != nil || !run.Archived || run.Metrics["x"] != 2 {
		t.Fatalf("GetRun archived: %+v %v", run, err)
	}
	if run, err := tracker.GetRun("e", "run_1"); err != nil || run.Archived {
		t.Fatalf("GetRun visible: %+v %v", run, err)
	}
	snapshot, err := tracker.GetExperiment("e")
	if err != nil || !reflect.DeepEqual(ids(snapshot.Runs), []string{"run_1", "run_2", "run_3", "run_4", "run_5"}) {
		t.Fatalf("GetExperiment: %v %v", ids(snapshot.Runs), err)
	}
	flags := []bool{false, true, false, true, false}
	for index, run := range snapshot.Runs {
		if run.Archived != flags[index] {
			t.Fatalf("GetExperiment flag of %s: %v", run.ID, run.Archived)
		}
	}

	// Archiving and restoring are idempotent and write nothing when nothing changes.
	files := snapshotFiles(t, dir)
	if run, err := tracker.ArchiveRun("e", "run_2"); err != nil || !run.Archived {
		t.Fatalf("second ArchiveRun: %+v %v", run, err)
	}
	if run, err := tracker.RestoreRun("e", "run_1"); err != nil || run.Archived {
		t.Fatalf("RestoreRun of a visible run: %+v %v", run, err)
	}
	if !reflect.DeepEqual(files, snapshotFiles(t, dir)) {
		t.Fatal("no-op archive/restore changed files")
	}

	// Unknown targets error without any change.
	for _, target := range []struct{ name, id string }{{"missing", "run_1"}, {"e", "run_404"}, {"e", ""}} {
		if _, err := tracker.ArchiveRun(target.name, target.id); err == nil {
			t.Fatalf("ArchiveRun(%q, %q) accepted", target.name, target.id)
		}
		if _, err := tracker.RestoreRun(target.name, target.id); err == nil {
			t.Fatalf("RestoreRun(%q, %q) accepted", target.name, target.id)
		}
	}
	if !reflect.DeepEqual(files, snapshotFiles(t, dir)) {
		t.Fatal("rejected archive/restore changed files")
	}

	// Existing mutations still work on archived runs and keep the flag.
	if run, err := tracker.UpdateRunParameters("e", "run_2", map[string]float64{"lr": 0.7}); err != nil || !run.Archived || num(run.Parameters["lr"]) != 0.7 {
		t.Fatalf("UpdateRunParameters on archived run: %+v %v", run, err)
	}
	if run, err := tracker.ReplaceRunTags("e", "run_2", map[string]string{"env": "stage"}); err != nil || !run.Archived || run.Tags["env"] != "stage" {
		t.Fatalf("ReplaceRunTags on archived run: %+v %v", run, err)
	}
	if run, err := tracker.RemoveRunMetric("e", "run_2", "w"); err != nil || !run.Archived || len(run.Metrics) != 1 {
		t.Fatalf("RemoveRunMetric on archived run: %+v %v", run, err)
	}
	if run, err := tracker.GetRun("e", "run_2"); err != nil || !run.Archived {
		t.Fatalf("flag lost after mutations: %+v %v", run, err)
	}
	// A visible run mutated afterwards stays visible.
	if run, err := tracker.UpdateRunParameters("e", "run_1", map[string]float64{"lr": 2}); err != nil || run.Archived {
		t.Fatalf("visible run mutated: %+v %v", run, err)
	}

	// The flag survives reopen and keeps filtering.
	reopened := openTracker(t, dir)
	runs, err := reopened.QueryRuns("e", experiment.Query{})
	if err != nil || !reflect.DeepEqual(ids(runs), []string{"run_1", "run_3", "run_5"}) {
		t.Fatalf("reopen default query: %v %v", ids(runs), err)
	}
	got, err := reopened.AggregateMetric("e", "x")
	if err != nil || !near(got.Value, 2.5) || got.Count != 2 {
		t.Fatalf("reopen aggregation: %+v %v", got, err)
	}

	// Restoring brings the run back everywhere, in stored order.
	if run, err := reopened.RestoreRun("e", "run_2"); err != nil || run.Archived {
		t.Fatalf("RestoreRun: %+v %v", run, err)
	}
	runs, err = reopened.QueryRuns("e", experiment.Query{})
	if err != nil || !reflect.DeepEqual(ids(runs), []string{"run_1", "run_2", "run_3", "run_5"}) {
		t.Fatalf("query after restore: %v %v", ids(runs), err)
	}
	got, err = reopened.AggregateMetric("e", "x", experiment.AggregateOptions{Type: "median"})
	if err != nil || !near(got.Value, 2) || got.Count != 3 {
		t.Fatalf("aggregation after restore: %+v %v", got, err)
	}
	again := openTracker(t, dir)
	if run, err := again.GetRun("e", "run_2"); err != nil || run.Archived {
		t.Fatalf("restore not persisted: %+v %v", run, err)
	}
	if run, err := again.GetRun("e", "run_4"); err != nil || !run.Archived {
		t.Fatalf("other archived run changed: %+v %v", run, err)
	}

	// Deleting an archived run is allowed and the global counter keeps moving.
	if err := again.DeleteRun("e", "run_4"); err != nil {
		t.Fatalf("DeleteRun of an archived run: %v", err)
	}
	next, err := again.LogRun("e")
	if err != nil || next.ID != "run_6" || next.Archived {
		t.Fatalf("LogRun after delete: %+v %v", next, err)
	}
}
GO
# The package timing is dropped so failure output is identical across candidate trees.
go test -count=1 "$work" 2>&1 | sed -E 's/^(ok|FAIL)([[:space:]]+[^[:space:]]+)[[:space:]]+[0-9.]+s$/\1\2/'
