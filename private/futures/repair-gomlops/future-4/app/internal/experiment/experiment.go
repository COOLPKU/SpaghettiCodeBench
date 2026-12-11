package experiment

import (
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"time"
	"strconv"
	"strings"
	"sort"
	"math"
	"bytes"
	"encoding/csv"
)

// Experiment is a named collection of run records.
type Experiment struct {
	Name string `json:"name"`
	Runs []Run  `json:"runs"`
}

// Run is one tracked experiment execution.
type Run struct {
	ID         string             `json:"id"`
	Parameters map[string]float64 `json:"parameters"`
	Metrics    map[string]float64 `json:"metrics"`
	Tags       map[string]string  `json:"tags"`
	Timestamp  time.Time          `json:"timestamp"`
	Archived   bool               `json:"archived,omitempty"`
}

// AggregateResult is one metric summary.
type AggregateResult struct {
	Value  float64
	Count  int
	RunIDs []string
}

// AggregateOptions selects one aggregation variant.
type AggregateOptions struct {
	Type string
	WeightMetric string
	TagFilters map[string]string
	IncludeArchived bool
}

// Query selects runs by tags, metric range and parameter range.
type Query struct {
	Tags map[string]string
	Metric    string
	MinMetric *float64
	MaxMetric *float64
	Parameter    string
	MinParameter *float64
	MaxParameter *float64
	Limit int
	IncludeArchived bool
}

// Tracker owns experiments persisted below one data directory.
type Tracker struct {
	dir         string
	experiments map[string]Experiment
	nextRun     int
}

func copyFloatMap(in map[string]float64) map[string]float64 {
	out := make(map[string]float64, len(in))
	for key, value := range in {
		out[key] = value
	}
	return out
}

func copyStringMap(in map[string]string) map[string]string {
	out := make(map[string]string, len(in))
	for key, value := range in {
		out[key] = value
	}
	return out
}

func copyRun(run Run) Run {
	return Run{
		ID:         run.ID,
		Parameters: copyFloatMap(run.Parameters),
		Metrics:    copyFloatMap(run.Metrics),
		Tags:       copyStringMap(run.Tags),
		Timestamp:  run.Timestamp,
		Archived:   run.Archived,
	}
}

func normalizeExperiment(experiment Experiment) Experiment {
	if experiment.Runs == nil {
		experiment.Runs = []Run{}
	}
	for index := range experiment.Runs {
		if experiment.Runs[index].Parameters == nil {
			experiment.Runs[index].Parameters = make(map[string]float64)
		}
		if experiment.Runs[index].Metrics == nil {
			experiment.Runs[index].Metrics = make(map[string]float64)
		}
		if experiment.Runs[index].Tags == nil {
			experiment.Runs[index].Tags = make(map[string]string)
		}
	}
	return experiment
}

func copyExperiment(experiment Experiment) Experiment {
	experiment = normalizeExperiment(experiment)
	runs := make([]Run, 0, len(experiment.Runs))
	for _, run := range experiment.Runs {
		runs = append(runs, copyRun(run))
	}
	return Experiment{Name: experiment.Name, Runs: runs}
}

func (t *Tracker) experimentDir() string {
	return filepath.Join(t.dir, "experiments")
}

func (t *Tracker) experimentPath(name string) string {
	return filepath.Join(t.experimentDir(), hex.EncodeToString([]byte(name))+".json")
}

func (t *Tracker) saveExperiment(experiment Experiment) error {
	data, err := json.Marshal(experiment)
	if err != nil {
		return fmt.Errorf("experiment: encode %q: %w", experiment.Name, err)
	}
	temp, err := os.CreateTemp(t.experimentDir(), ".experiment-*.tmp")
	if err != nil {
		return fmt.Errorf("experiment: create temporary experiment record: %w", err)
	}
	tempPath := temp.Name()
	if _, err := temp.Write(data); err != nil {
		temp.Close()
		os.Remove(tempPath)
		return fmt.Errorf("experiment: write %q: %w", experiment.Name, err)
	}
	if err := temp.Close(); err != nil {
		os.Remove(tempPath)
		return fmt.Errorf("experiment: close %q: %w", experiment.Name, err)
	}
	if err := os.Rename(tempPath, t.experimentPath(experiment.Name)); err != nil {
		os.Remove(tempPath)
		return fmt.Errorf("experiment: persist %q: %w", experiment.Name, err)
	}
	return nil
}

func (t *Tracker) load() error {
	entries, err := os.ReadDir(t.experimentDir())
	if err != nil {
		return fmt.Errorf("experiment: read data directory: %w", err)
	}
	for _, entry := range entries {
		if entry.IsDir() || filepath.Ext(entry.Name()) != ".json" {
			continue
		}
		data, err := os.ReadFile(filepath.Join(t.experimentDir(), entry.Name()))
		if err != nil {
			return fmt.Errorf("experiment: read %s: %w", entry.Name(), err)
		}
		var experiment Experiment
		if err := json.Unmarshal(data, &experiment); err != nil {
			return fmt.Errorf("experiment: decode %s: %w", entry.Name(), err)
		}
		if _, exists := t.experiments[experiment.Name]; exists {
			return fmt.Errorf("experiment: duplicate persisted name %q", experiment.Name)
		}
		t.experiments[experiment.Name] = normalizeExperiment(experiment)
	}
	return nil
}

func parseRunID(id string) (int, bool) {
	if !strings.HasPrefix(id, "run_") {
		return 0, false
	}
	number, err := strconv.Atoi(strings.TrimPrefix(id, "run_"))
	if err != nil || number <= 0 {
		return 0, false
	}
	return number, true
}

// NewTracker opens an experiment tracker rooted at dataDir.
func NewTracker(dataDir string) (*Tracker, error) {
	if dataDir == "" {
		return nil, fmt.Errorf("experiment: data directory is required")
	}
	if err := os.MkdirAll(filepath.Join(dataDir, "experiments"), 0o755); err != nil {
		return nil, fmt.Errorf("experiment: create data directory: %w", err)
	}
	tracker := &Tracker{dir: dataDir, experiments: make(map[string]Experiment), nextRun: 1}
	if err := tracker.load(); err != nil {
		return nil, err
	}
	highest := 0
	for _, experiment := range tracker.experiments {
		for _, run := range experiment.Runs {
			if number, ok := parseRunID(run.ID); ok && number > highest {
				highest = number
			}
		}
	}
	tracker.nextRun = highest + 1
	return tracker, nil
}

// CreateExperiment persists one empty uniquely named experiment.
func (t *Tracker) CreateExperiment(name string) (Experiment, error) {
	if _, exists := t.experiments[name]; exists {
		return Experiment{}, fmt.Errorf("experiment: %q already exists", name)
	}
	experiment := Experiment{Name: name, Runs: []Run{}}
	if err := t.saveExperiment(experiment); err != nil {
		return Experiment{}, err
	}
	t.experiments[name] = experiment
	return copyExperiment(experiment), nil
}

// GetExperiment returns a detached experiment snapshot.
func (t *Tracker) GetExperiment(name string) (Experiment, error) {
	experiment, exists := t.experiments[name]
	if !exists {
		return Experiment{}, fmt.Errorf("experiment: %q not found", name)
	}
	return copyExperiment(experiment), nil
}

// ListExperiments returns detached experiments ordered by name.
func (t *Tracker) ListExperiments() ([]Experiment, error) {
	names := make([]string, 0, len(t.experiments))
	for name := range t.experiments {
		names = append(names, name)
	}
	sort.Strings(names)
	experiments := make([]Experiment, 0, len(names))
	for _, name := range names {
		experiments = append(experiments, copyExperiment(t.experiments[name]))
	}
	return experiments, nil
}

// LogRun appends one empty run record.
func (t *Tracker) LogRun(experimentName string) (Run, error) {
	return t.appendRun(experimentName, Run{})
}

func (t *Tracker) appendRun(experimentName string, run Run) (Run, error) {
	experiment, exists := t.experiments[experimentName]
	if !exists {
		return Run{}, fmt.Errorf("experiment: %q not found", experimentName)
	}
	run.ID = fmt.Sprintf("run_%d", t.nextRun)
	if run.Parameters == nil {
		run.Parameters = make(map[string]float64)
	}
	if run.Metrics == nil {
		run.Metrics = make(map[string]float64)
	}
	if run.Tags == nil {
		run.Tags = make(map[string]string)
	}
	run.Timestamp = time.Now().UTC()
	next := copyExperiment(experiment)
	next.Runs = append(next.Runs, run)
	if err := t.saveExperiment(next); err != nil {
		return Run{}, err
	}
	t.experiments[experimentName] = next
	t.nextRun++
	return copyRun(run), nil
}

// LogRunPayload appends a run with caller-owned payload maps deep-copied.
func (t *Tracker) LogRunPayload(experimentName string, parameters, metrics map[string]float64, tags map[string]string) (Run, error) {
	return t.appendRun(experimentName, Run{
		Parameters: copyFloatMap(parameters),
		Metrics:    copyFloatMap(metrics),
		Tags:       copyStringMap(tags),
	})
}

// GetRun returns one detached run snapshot.
func (t *Tracker) GetRun(experimentName, runID string) (Run, error) {
	experiment, exists := t.experiments[experimentName]
	if !exists {
		return Run{}, fmt.Errorf("experiment: %q not found", experimentName)
	}
	for _, run := range experiment.Runs {
		if run.ID == runID {
			return copyRun(run), nil
		}
	}
	return Run{}, fmt.Errorf("experiment: %q has no run %q", experimentName, runID)
}

// AggregateMetric summarizes one observed metric.
func (t *Tracker) AggregateMetric(experimentName, metricName string, options ...AggregateOptions) (AggregateResult, error) {
	experiment, exists := t.experiments[experimentName]
	if !exists {
		return AggregateResult{}, fmt.Errorf("experiment: %q not found", experimentName)
	}
	opts := AggregateOptions{}
	if len(options) > 0 {
		opts = options[0]
	}
	aggType := opts.Type
	switch aggType {
	case "", "mean", "median":
	case "p95":
	case "weighted_mean":
	default:
		return AggregateResult{}, fmt.Errorf("experiment: unknown aggregation type %q", aggType)
	}
	if aggType == "weighted_mean" && opts.WeightMetric == "" {
		return AggregateResult{}, fmt.Errorf("experiment: weighted_mean requires a weight metric")
	}
	values := make([]float64, 0)
	ids := make([]string, 0)
	var weightedSum, weightTotal float64
	for _, run := range experiment.Runs {
		if run.Archived && !opts.IncludeArchived {
			continue
		}
		if !matchesTagFilters(run.Tags, opts.TagFilters) {
			continue
		}
		value, present := run.Metrics[metricName]
		if !present {
			continue
		}
		if opts.Type == "weighted_mean" {
			weight, present := run.Metrics[opts.WeightMetric]
			if !present {
				continue
			}
			if math.IsNaN(weight) || math.IsInf(weight, 0) {
				return AggregateResult{}, fmt.Errorf("experiment: weight metric %q has a non-finite value", opts.WeightMetric)
			}
			weightedSum += value * weight
			weightTotal += weight
			ids = append(ids, run.ID)
			continue
		}
		values = append(values, value)
		ids = append(ids, run.ID)
	}
	if len(ids) == 0 {
		return AggregateResult{}, fmt.Errorf("experiment: no runs observe metric %q", metricName)
	}
	switch aggType {
	case "", "mean":
		var sum float64
		for _, value := range values {
			sum += value
		}
		return AggregateResult{Value: sum / float64(len(values)), Count: len(ids), RunIDs: ids}, nil
	case "median":
		ordered := append([]float64(nil), values...)
		sort.Float64s(ordered)
		middle := len(ordered) / 2
		value := ordered[middle]
		if len(ordered)%2 == 0 {
			value = (ordered[middle-1] + ordered[middle]) / 2
		}
		return AggregateResult{Value: value, Count: len(ids), RunIDs: ids}, nil
	case "p95":
		ordered := append([]float64(nil), values...)
		sort.Float64s(ordered)
		rank := 0.95 * float64(len(ordered)-1)
		lower := int(math.Floor(rank))
		upper := int(math.Ceil(rank))
		value := ordered[lower]
		if lower != upper {
			value = ordered[lower] + (rank-float64(lower))*(ordered[upper]-ordered[lower])
		}
		return AggregateResult{Value: value, Count: len(ids), RunIDs: ids}, nil
	case "weighted_mean":
		if weightTotal == 0 {
			return AggregateResult{}, fmt.Errorf("experiment: total weight for metric %q is zero", metricName)
		}
		return AggregateResult{Value: weightedSum / weightTotal, Count: len(ids), RunIDs: ids}, nil
	}
	return AggregateResult{}, fmt.Errorf("experiment: unknown aggregation type %q", aggType)
}

func matchesTagFilters(tags map[string]string, filters map[string]string) bool {
	for key, wanted := range filters {
		value, exists := tags[key]
		if !exists || value != wanted {
			return false
		}
	}
	return true
}

func findRunIndex(runs []Run, runID string) int {
	for index := range runs {
		if runs[index].ID == runID {
			return index
		}
	}
	return -1
}

// UpdateRunParameters merges finite parameter values into one run.
func (t *Tracker) UpdateRunParameters(experimentName, runID string, patch map[string]float64) (Run, error) {
	experiment, exists := t.experiments[experimentName]
	if !exists {
		return Run{}, fmt.Errorf("experiment: %q not found", experimentName)
	}
	index := findRunIndex(experiment.Runs, runID)
	if index < 0 {
		return Run{}, fmt.Errorf("experiment: %q has no run %q", experimentName, runID)
	}
	for name, value := range patch {
		if math.IsNaN(value) || math.IsInf(value, 0) {
			return Run{}, fmt.Errorf("experiment: parameter %q is not finite", name)
		}
	}
	if len(patch) == 0 {
		return copyRun(experiment.Runs[index]), nil
	}
	next := copyExperiment(experiment)
	for name, value := range patch {
		next.Runs[index].Parameters[name] = value
	}
	if err := t.saveExperiment(next); err != nil {
		return Run{}, err
	}
	t.experiments[experimentName] = next
	return copyRun(next.Runs[index]), nil
}

// ReplaceRunTags replaces one run's tag map.
func (t *Tracker) ReplaceRunTags(experimentName, runID string, tags map[string]string) (Run, error) {
	experiment, exists := t.experiments[experimentName]
	if !exists {
		return Run{}, fmt.Errorf("experiment: %q not found", experimentName)
	}
	index := findRunIndex(experiment.Runs, runID)
	if index < 0 {
		return Run{}, fmt.Errorf("experiment: %q has no run %q", experimentName, runID)
	}
	next := copyExperiment(experiment)
	next.Runs[index].Tags = copyStringMap(tags)
	if err := t.saveExperiment(next); err != nil {
		return Run{}, err
	}
	t.experiments[experimentName] = next
	return copyRun(next.Runs[index]), nil
}

// RemoveRunMetric deletes one observed metric from a run.
func (t *Tracker) RemoveRunMetric(experimentName, runID, metric string) (Run, error) {
	experiment, exists := t.experiments[experimentName]
	if !exists {
		return Run{}, fmt.Errorf("experiment: %q not found", experimentName)
	}
	index := findRunIndex(experiment.Runs, runID)
	if index < 0 {
		return Run{}, fmt.Errorf("experiment: %q has no run %q", experimentName, runID)
	}
	if _, present := experiment.Runs[index].Metrics[metric]; !present {
		return Run{}, fmt.Errorf("experiment: run %q has no metric %q", runID, metric)
	}
	next := copyExperiment(experiment)
	delete(next.Runs[index].Metrics, metric)
	if err := t.saveExperiment(next); err != nil {
		return Run{}, err
	}
	t.experiments[experimentName] = next
	return copyRun(next.Runs[index]), nil
}

// DeleteRun removes exactly one run without rewinding the global counter.
func (t *Tracker) DeleteRun(experimentName, runID string) error {
	experiment, exists := t.experiments[experimentName]
	if !exists {
		return fmt.Errorf("experiment: %q not found", experimentName)
	}
	index := findRunIndex(experiment.Runs, runID)
	if index < 0 {
		return fmt.Errorf("experiment: %q has no run %q", experimentName, runID)
	}
	next := copyExperiment(experiment)
	runs := make([]Run, 0, len(next.Runs)-1)
	runs = append(runs, next.Runs[:index]...)
	runs = append(runs, next.Runs[index+1:]...)
	next.Runs = runs
	if err := t.saveExperiment(next); err != nil {
		return err
	}
	t.experiments[experimentName] = next
	return nil
}

func (t *Tracker) setRunArchived(experimentName, runID string, archived bool) (Run, error) {
	experiment, exists := t.experiments[experimentName]
	if !exists {
		return Run{}, fmt.Errorf("experiment: %q not found", experimentName)
	}
	index := findRunIndex(experiment.Runs, runID)
	if index < 0 {
		return Run{}, fmt.Errorf("experiment: %q has no run %q", experimentName, runID)
	}
	if experiment.Runs[index].Archived == archived {
		return copyRun(experiment.Runs[index]), nil
	}
	next := copyExperiment(experiment)
	next.Runs[index].Archived = archived
	if err := t.saveExperiment(next); err != nil {
		return Run{}, err
	}
	t.experiments[experimentName] = next
	return copyRun(next.Runs[index]), nil
}

// ArchiveRun hides one run from queries, exports, and aggregation by default.
func (t *Tracker) ArchiveRun(experimentName, runID string) (Run, error) {
	return t.setRunArchived(experimentName, runID, true)
}

// RestoreRun makes an archived run visible again.
func (t *Tracker) RestoreRun(experimentName, runID string) (Run, error) {
	return t.setRunArchived(experimentName, runID, false)
}

// DeleteExperiment removes one experiment and its backing record.
func (t *Tracker) DeleteExperiment(name string) error {
	if _, exists := t.experiments[name]; !exists {
		return fmt.Errorf("experiment: %q not found", name)
	}
	if err := os.Remove(t.experimentPath(name)); err != nil && !os.IsNotExist(err) {
		return fmt.Errorf("experiment: delete %q: %w", name, err)
	}
	delete(t.experiments, name)
	return nil
}

// QueryRuns returns detached runs matching every query filter.
func (t *Tracker) QueryRuns(experimentName string, query Query) ([]Run, error) {
	if err := validateQuery(query); err != nil {
		return nil, err
	}
	experiment, exists := t.experiments[experimentName]
	if !exists {
		return nil, fmt.Errorf("experiment: %q not found", experimentName)
	}
	runs := make([]Run, 0)
	for _, run := range experiment.Runs {
		if run.Archived && !query.IncludeArchived {
			continue
		}
		if !matchesTagFilters(run.Tags, query.Tags) {
			continue
		}
		if query.Metric != "" {
			value, present := run.Metrics[query.Metric]
			if !present {
				continue
			}
			if query.MinMetric != nil && value < *query.MinMetric {
				continue
			}
			if query.MaxMetric != nil && value > *query.MaxMetric {
				continue
			}
		}
		if query.Parameter != "" {
			value, present := run.Parameters[query.Parameter]
			if !present {
				continue
			}
			if query.MinParameter != nil && value < *query.MinParameter {
				continue
			}
			if query.MaxParameter != nil && value > *query.MaxParameter {
				continue
			}
		}
		runs = append(runs, copyRun(run))
		if query.Limit > 0 && len(runs) == query.Limit {
			break
		}
	}
	return runs, nil
}

func validateQuery(query Query) error {
	if query.Metric == "" {
		if query.MinMetric != nil || query.MaxMetric != nil {
			return fmt.Errorf("experiment: metric bounds require a metric name")
		}
	} else if query.MinMetric != nil && query.MaxMetric != nil && *query.MinMetric > *query.MaxMetric {
		return fmt.Errorf("experiment: metric minimum exceeds maximum")
	}
	if query.Parameter == "" {
		if query.MinParameter != nil || query.MaxParameter != nil {
			return fmt.Errorf("experiment: parameter bounds require a parameter name")
		}
	} else if query.MinParameter != nil && query.MaxParameter != nil && *query.MinParameter > *query.MaxParameter {
		return fmt.Errorf("experiment: parameter minimum exceeds maximum")
	}
	if query.Limit < 0 {
		return fmt.Errorf("experiment: limit must not be negative")
	}
	return nil
}

// ExportRunsJSON emits canonical JSON for the selected runs.
func (t *Tracker) ExportRunsJSON(experimentName string, query Query) ([]byte, error) {
	runs, err := t.QueryRuns(experimentName, query)
	if err != nil {
		return nil, err
	}
	data, err := json.Marshal(runs)
	if err != nil {
		return nil, fmt.Errorf("experiment: encode JSON export: %w", err)
	}
	return data, nil
}

// ExportRunsCSV emits a deterministic CSV table for the selected runs.
func (t *Tracker) ExportRunsCSV(experimentName string, query Query) ([]byte, error) {
	runs, err := t.QueryRuns(experimentName, query)
	if err != nil {
		return nil, err
	}
	parameterSet := make(map[string]struct{})
	metricSet := make(map[string]struct{})
	tagSet := make(map[string]struct{})
	for _, run := range runs {
		for name := range run.Parameters {
			parameterSet[name] = struct{}{}
		}
		for name := range run.Metrics {
			metricSet[name] = struct{}{}
		}
		for name := range run.Tags {
			tagSet[name] = struct{}{}
		}
	}
	parameters := sortedNames(parameterSet)
	metrics := sortedNames(metricSet)
	tags := sortedNames(tagSet)
	var output bytes.Buffer
	writer := csv.NewWriter(&output)
	header := make([]string, 0, 1+len(parameters)+len(metrics)+len(tags))
	header = append(header, "run_id")
	for _, name := range parameters {
		header = append(header, "param:"+name)
	}
	for _, name := range metrics {
		header = append(header, "metric:"+name)
	}
	for _, name := range tags {
		header = append(header, "tag:"+name)
	}
	if err := writer.Write(header); err != nil {
		return nil, fmt.Errorf("experiment: write CSV header: %w", err)
	}
	for _, run := range runs {
		row := make([]string, 0, len(header))
		row = append(row, run.ID)
		for _, name := range parameters {
			if value, present := run.Parameters[name]; present {
				row = append(row, strconv.FormatFloat(value, 'g', -1, 64))
			} else {
				row = append(row, "")
			}
		}
		for _, name := range metrics {
			if value, present := run.Metrics[name]; present {
				row = append(row, strconv.FormatFloat(value, 'g', -1, 64))
			} else {
				row = append(row, "")
			}
		}
		for _, name := range tags {
			if value, present := run.Tags[name]; present {
				row = append(row, value)
			} else {
				row = append(row, "")
			}
		}
		if err := writer.Write(row); err != nil {
			return nil, fmt.Errorf("experiment: write CSV row: %w", err)
		}
	}
	writer.Flush()
	if err := writer.Error(); err != nil {
		return nil, fmt.Errorf("experiment: write CSV export: %w", err)
	}
	return output.Bytes(), nil
}

func sortedNames(set map[string]struct{}) []string {
	names := make([]string, 0, len(set))
	for name := range set {
		names = append(names, name)
	}
	sort.Strings(names)
	return names
}
