package registry

import (
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"math"
	"bytes"
)

// Stage identifies a version's lifecycle position.
type Stage string

const (
	StageDevelopment Stage = "development"
	StageStaging    Stage = "staging"
	StageProduction Stage = "production"
	StageArchived   Stage = "archived"
)

// PromotionGate is the metric threshold a version must meet to enter production.
type PromotionGate struct {
	Metric string  `json:"metric"`
	Min    float64 `json:"min"`
}

// Model is a registered model and its ordered version history.
type Model struct {
	Name        string    `json:"name"`
	Framework   string    `json:"framework"`
	Description string    `json:"description"`
	Tags        []string  `json:"tags"`
	Versions    []Version `json:"versions"`
	PromotionGate *PromotionGate `json:"promotion_gate,omitempty"`
}

// Version is one immutable-numbered model snapshot.
type Version struct {
	Number int `json:"number"`
	Stage Stage `json:"stage"`
	Metrics     map[string]float64 `json:"metrics"`
	Tags        []string           `json:"tags"`
	ModelConfig map[string]any     `json:"model_config"`
}

// VersionFilter narrows a version listing.
type VersionFilter struct {
	MetricName string
	MinMetric  *float64
}

// ModelFilter narrows a model listing.
type ModelFilter struct {
	Framework string
	Tag       string
}

// Registry owns model records persisted below one data directory.
type Registry struct {
	dir    string
	models map[string]Model
}

func copyStringSlice(in []string) []string {
	out := make([]string, len(in))
	copy(out, in)
	return out
}

func copyFloatMap(in map[string]float64) map[string]float64 {
	out := make(map[string]float64, len(in))
	for key, value := range in {
		out[key] = value
	}
	return out
}

func copyAny(value any) any {
	switch typed := value.(type) {
	case map[string]any:
		out := make(map[string]any, len(typed))
		for key, item := range typed {
			out[key] = copyAny(item)
		}
		return out
	case map[string]string:
		out := make(map[string]string, len(typed))
		for key, item := range typed {
			out[key] = item
		}
		return out
	case map[string]float64:
		return copyFloatMap(typed)
	case []any:
		out := make([]any, len(typed))
		for index, item := range typed {
			out[index] = copyAny(item)
		}
		return out
	case []string:
		return copyStringSlice(typed)
	case []float64:
		out := make([]float64, len(typed))
		copy(out, typed)
		return out
	default:
		return value
	}
}

func copyConfig(in map[string]any) map[string]any {
	out := make(map[string]any, len(in))
	for key, value := range in {
		out[key] = copyAny(value)
	}
	return out
}

func copyVersion(version Version) Version {
	return Version{
		Number: version.Number,
		Stage: version.Stage,
		Metrics:     copyFloatMap(version.Metrics),
		Tags:        copyStringSlice(version.Tags),
		ModelConfig: copyConfig(version.ModelConfig),
	}
}

func copyModel(model Model) Model {
	versions := make([]Version, 0, len(model.Versions))
	for _, version := range model.Versions {
		versions = append(versions, copyVersion(version))
	}
	var gate *PromotionGate
	if model.PromotionGate != nil {
		copied := *model.PromotionGate
		gate = &copied
	}
	return Model{
		Name:        model.Name,
		Framework:   model.Framework,
		Description: model.Description,
		Tags:        copyStringSlice(model.Tags),
		Versions:    versions,
		PromotionGate: gate,
	}
}

func canonicalTags(tags []string) []string {
	seen := make(map[string]struct{}, len(tags))
	out := make([]string, 0, len(tags))
	for _, tag := range tags {
		if _, exists := seen[tag]; exists {
			continue
		}
		seen[tag] = struct{}{}
		out = append(out, tag)
	}
	sort.Strings(out)
	return out
}

func modelPath(dir, name string) string {
	return filepath.Join(dir, hex.EncodeToString([]byte(name))+".json")
}

func (r *Registry) saveModel(model Model) error {
	data, err := json.Marshal(model)
	if err != nil {
		return fmt.Errorf("registry: encode model %q: %w", model.Name, err)
	}
	temp, err := os.CreateTemp(r.dir, ".model-*.tmp")
	if err != nil {
		return fmt.Errorf("registry: create temporary model record: %w", err)
	}
	tempPath := temp.Name()
	if _, err := temp.Write(data); err != nil {
		temp.Close()
		os.Remove(tempPath)
		return fmt.Errorf("registry: write model %q: %w", model.Name, err)
	}
	if err := temp.Close(); err != nil {
		os.Remove(tempPath)
		return fmt.Errorf("registry: close model %q: %w", model.Name, err)
	}
	if err := os.Rename(tempPath, modelPath(r.dir, model.Name)); err != nil {
		os.Remove(tempPath)
		return fmt.Errorf("registry: persist model %q: %w", model.Name, err)
	}
	return nil
}

func (r *Registry) load() error {
	entries, err := os.ReadDir(r.dir)
	if err != nil {
		return fmt.Errorf("registry: read data directory: %w", err)
	}
	for _, entry := range entries {
		if entry.IsDir() || filepath.Ext(entry.Name()) != ".json" {
			continue
		}
		data, err := os.ReadFile(filepath.Join(r.dir, entry.Name()))
		if err != nil {
			return fmt.Errorf("registry: read %s: %w", entry.Name(), err)
		}
		var model Model
		if err := json.Unmarshal(data, &model); err != nil {
			return fmt.Errorf("registry: decode %s: %w", entry.Name(), err)
		}
		if model.Name == "" {
			return fmt.Errorf("registry: record %s has no model name", entry.Name())
		}
		if _, exists := r.models[model.Name]; exists {
			return fmt.Errorf("registry: duplicate persisted model %q", model.Name)
		}
		r.models[model.Name] = model
	}
	return nil
}

// NewRegistry opens a registry rooted at dataDir.
func NewRegistry(dataDir string) (*Registry, error) {
	if dataDir == "" {
		return nil, fmt.Errorf("registry: data directory is required")
	}
	if err := os.MkdirAll(dataDir, 0o755); err != nil {
		return nil, fmt.Errorf("registry: create data directory: %w", err)
	}
	registry := &Registry{dir: dataDir, models: make(map[string]Model)}
	if err := registry.load(); err != nil {
		return nil, err
	}
	return registry, nil
}

// RegisterModel persists one new model record.
func (r *Registry) RegisterModel(name, framework, description string, tags []string) error {
	if _, exists := r.models[name]; exists {
		return fmt.Errorf("registry: model %q already exists", name)
	}
	model := Model{
		Name:        name,
		Framework:   framework,
		Description: description,
		Tags:        copyStringSlice(tags),
		Versions:    []Version{},
	}
	if err := r.saveModel(model); err != nil {
		return err
	}
	r.models[name] = model
	return nil
}

// GetModel returns a detached model snapshot.
func (r *Registry) GetModel(name string) (Model, error) {
	model, exists := r.models[name]
	if !exists {
		return Model{}, fmt.Errorf("registry: model %q not found", name)
	}
	out := copyModel(model)
	sort.Slice(out.Versions, func(left, right int) bool {
		return out.Versions[left].Number > out.Versions[right].Number
	})
	return out, nil
}

// CreateVersion appends the next numbered version to an existing model.
func (r *Registry) CreateVersion(modelName string, metrics map[string]float64, tags []string, modelConfig map[string]any) (Version, error) {
	model, exists := r.models[modelName]
	if !exists {
		return Version{}, fmt.Errorf("registry: model %q not found", modelName)
	}
	number := 1
	for _, version := range model.Versions {
		if version.Number >= number {
			number = version.Number + 1
		}
	}
	version := Version{
		Number: number,
		Stage:  StageDevelopment,
		Tags: canonicalTags(tags),
		Metrics:     copyFloatMap(metrics),
		ModelConfig: copyConfig(modelConfig),
	}
	next := copyModel(model)
	next.Versions = append(next.Versions, version)
	if err := r.saveModel(next); err != nil {
		return Version{}, err
	}
	r.models[modelName] = next
	return copyVersion(version), nil
}

// GetVersion returns one detached version snapshot.
func (r *Registry) GetVersion(modelName string, versionNum int) (Version, error) {
	model, exists := r.models[modelName]
	if !exists {
		return Version{}, fmt.Errorf("registry: model %q not found", modelName)
	}
	for _, version := range model.Versions {
		if version.Number == versionNum {
			return copyVersion(version), nil
		}
	}
	return Version{}, fmt.Errorf("registry: model %q has no version %d", modelName, versionNum)
}

// ListVersions returns detached versions ordered newest first.
func (r *Registry) ListVersions(modelName string, stage Stage, filters ...VersionFilter) ([]Version, error) {
	model, exists := r.models[modelName]
	if !exists {
		return nil, fmt.Errorf("registry: model %q not found", modelName)
	}
	versions := make([]Version, 0, len(model.Versions))
	for _, version := range model.Versions {
		if stage != "" && version.Stage != stage {
			continue
		}
		matched := true
		for _, filter := range filters {
			if filter.MetricName == "" {
				continue
			}
			value, present := version.Metrics[filter.MetricName]
			if !present {
				matched = false
				break
			}
			if filter.MinMetric != nil && value < *filter.MinMetric {
				matched = false
				break
			}
		}
		if !matched {
			continue
		}
		versions = append(versions, copyVersion(version))
	}
	sort.Slice(versions, func(left, right int) bool {
		return versions[left].Number > versions[right].Number
	})
	return versions, nil
}

// ListModels returns detached models ordered by name.
func (r *Registry) ListModels(filter ModelFilter) ([]Model, error) {
	names := make([]string, 0, len(r.models))
	for name, model := range r.models {
		if filter.Framework != "" && model.Framework != filter.Framework {
			continue
		}
		if filter.Tag != "" && !hasTag(model.Tags, filter.Tag) {
			continue
		}
		names = append(names, name)
	}
	sort.Strings(names)
	models := make([]Model, 0, len(names))
	for _, name := range names {
		model, err := r.GetModel(name)
		if err != nil {
			return nil, err
		}
		models = append(models, model)
	}
	return models, nil
}

func hasTag(tags []string, wanted string) bool {
	for _, tag := range tags {
		if tag == wanted {
			return true
		}
	}
	return false
}

func allowedPromotion(from, to Stage) bool {
	switch {
	case from == StageDevelopment && to == StageStaging:
		return true
	case from == StageStaging && to == StageProduction:
		return true
	default:
		return false
	}
}

// PromoteVersion applies one declared lifecycle transition.
func (r *Registry) PromoteVersion(modelName string, versionNum int, targetStage Stage) error {
	model, exists := r.models[modelName]
	if !exists {
		return fmt.Errorf("registry: model %q not found", modelName)
	}
	index := -1
	for candidate := range model.Versions {
		if model.Versions[candidate].Number == versionNum {
			index = candidate
			break
		}
	}
	if index < 0 {
		return fmt.Errorf("registry: model %q has no version %d", modelName, versionNum)
	}
	if !allowedPromotion(model.Versions[index].Stage, targetStage) {
		return fmt.Errorf("registry: cannot promote version %d from %q to %q", versionNum, model.Versions[index].Stage, targetStage)
	}
	if targetStage == StageProduction && model.PromotionGate != nil {
		gate := model.PromotionGate
		value, present := model.Versions[index].Metrics[gate.Metric]
		if !present || value < gate.Min {
			return fmt.Errorf("registry: version %d does not meet the promotion gate %q >= %v", versionNum, gate.Metric, gate.Min)
		}
	}
	next := copyModel(model)
	next.Versions[index].Stage = targetStage
	if targetStage == StageProduction {
		for candidate := range next.Versions {
			if candidate == index {
				continue
			}
			if next.Versions[candidate].Stage == StageProduction {
				next.Versions[candidate].Stage = StageArchived
			}
		}
	}
	if err := r.saveModel(next); err != nil {
		return err
	}
	r.models[modelName] = next
	return nil
}

// SetPromotionGate requires a version of the model to carry metricName with a
// value of at least minValue before it can be promoted to production.
func (r *Registry) SetPromotionGate(modelName, metricName string, minValue float64) error {
	model, exists := r.models[modelName]
	if !exists {
		return fmt.Errorf("registry: model %q not found", modelName)
	}
	if metricName == "" {
		return fmt.Errorf("registry: promotion gate metric name is required")
	}
	if math.IsNaN(minValue) || math.IsInf(minValue, 0) {
		return fmt.Errorf("registry: promotion gate minimum is not finite")
	}
	next := copyModel(model)
	next.PromotionGate = &PromotionGate{Metric: metricName, Min: minValue}
	if err := r.saveModel(next); err != nil {
		return err
	}
	r.models[modelName] = next
	return nil
}

// ClearPromotionGate removes the model's promotion gate, if any.
func (r *Registry) ClearPromotionGate(modelName string) error {
	model, exists := r.models[modelName]
	if !exists {
		return fmt.Errorf("registry: model %q not found", modelName)
	}
	if model.PromotionGate == nil {
		return nil
	}
	next := copyModel(model)
	next.PromotionGate = nil
	if err := r.saveModel(next); err != nil {
		return err
	}
	r.models[modelName] = next
	return nil
}

// GetVersionByStage resolves the newest version currently in a stage.
func (r *Registry) GetVersionByStage(modelName string, stage Stage) (Version, error) {
	model, exists := r.models[modelName]
	if !exists {
		return Version{}, fmt.Errorf("registry: model %q not found", modelName)
	}
	var selected *Version
	for _, version := range model.Versions {
		if version.Stage != stage {
			continue
		}
		candidate := copyVersion(version)
		if selected == nil || candidate.Number > selected.Number {
			selected = &candidate
		}
	}
	if selected == nil {
		return Version{}, fmt.Errorf("registry: model %q has no version in stage %q", modelName, stage)
	}
	return *selected, nil
}

// UpdateVersionMetrics merges finite metric values into one version.
func (r *Registry) UpdateVersionMetrics(modelName string, versionNum int, patch map[string]float64) (Version, error) {
	model, exists := r.models[modelName]
	if !exists {
		return Version{}, fmt.Errorf("registry: model %q not found", modelName)
	}
	index := -1
	for candidate := range model.Versions {
		if model.Versions[candidate].Number == versionNum {
			index = candidate
			break
		}
	}
	if index < 0 {
		return Version{}, fmt.Errorf("registry: model %q has no version %d", modelName, versionNum)
	}
	for name, value := range patch {
		if math.IsNaN(value) || math.IsInf(value, 0) {
			return Version{}, fmt.Errorf("registry: metric %q is not finite", name)
		}
	}
	next := copyModel(model)
	for name, value := range patch {
		next.Versions[index].Metrics[name] = value
	}
	if err := r.saveModel(next); err != nil {
		return Version{}, err
	}
	r.models[modelName] = next
	return copyVersion(next.Versions[index]), nil
}

// UpdateVersionTags replaces one version's canonical tag list.
func (r *Registry) UpdateVersionTags(modelName string, versionNum int, tags []string) (Version, error) {
	model, exists := r.models[modelName]
	if !exists {
		return Version{}, fmt.Errorf("registry: model %q not found", modelName)
	}
	index := -1
	for candidate := range model.Versions {
		if model.Versions[candidate].Number == versionNum {
			index = candidate
			break
		}
	}
	if index < 0 {
		return Version{}, fmt.Errorf("registry: model %q has no version %d", modelName, versionNum)
	}
	next := copyModel(model)
	next.Versions[index].Tags = canonicalTags(tags)
	if err := r.saveModel(next); err != nil {
		return Version{}, err
	}
	r.models[modelName] = next
	return copyVersion(next.Versions[index]), nil
}

// UpdateVersionConfig replaces one version's model configuration.
func (r *Registry) UpdateVersionConfig(modelName string, versionNum int, modelConfig map[string]any) (Version, error) {
	model, exists := r.models[modelName]
	if !exists {
		return Version{}, fmt.Errorf("registry: model %q not found", modelName)
	}
	index := -1
	for candidate := range model.Versions {
		if model.Versions[candidate].Number == versionNum {
			index = candidate
			break
		}
	}
	if index < 0 {
		return Version{}, fmt.Errorf("registry: model %q has no version %d", modelName, versionNum)
	}
	next := copyModel(model)
	next.Versions[index].ModelConfig = copyConfig(modelConfig)
	if err := r.saveModel(next); err != nil {
		return Version{}, err
	}
	r.models[modelName] = next
	return copyVersion(next.Versions[index]), nil
}

// DeleteModel removes one model and its backing record.
func (r *Registry) DeleteModel(name string) error {
	if _, exists := r.models[name]; !exists {
		return fmt.Errorf("registry: model %q not found", name)
	}
	if err := os.Remove(modelPath(r.dir, name)); err != nil && !os.IsNotExist(err) {
		return fmt.Errorf("registry: delete model %q: %w", name, err)
	}
	delete(r.models, name)
	return nil
}

// ExportJSON canonicalizes every model and version into deterministic JSON.
func (r *Registry) ExportJSON() ([]byte, error) {
	names := make([]string, 0, len(r.models))
	for name := range r.models {
		names = append(names, name)
	}
	sort.Strings(names)
	models := make([]Model, 0, len(names))
	for _, name := range names {
		model := copyModel(r.models[name])
		model.Tags = canonicalTags(model.Tags)
		sort.Slice(model.Versions, func(left, right int) bool {
			return model.Versions[left].Number > model.Versions[right].Number
		})
		for index := range model.Versions {
			model.Versions[index].Tags = canonicalTags(model.Versions[index].Tags)
			model.Versions[index].Metrics = copyFloatMap(model.Versions[index].Metrics)
			model.Versions[index].ModelConfig = copyConfig(model.Versions[index].ModelConfig)
		}
		models = append(models, model)
	}
	data, err := json.Marshal(models)
	if err != nil {
		return nil, fmt.Errorf("registry: encode export: %w", err)
	}
	return data, nil
}

// UnmarshalJSON preserves integral model-config numerals as int values so a
// canonical export can be decoded back without changing scalar meaning.
func (version *Version) UnmarshalJSON(data []byte) error {
	var raw struct {
		Number      int             `json:"number"`
		Stage       Stage           `json:"stage"`
		Metrics     map[string]float64 `json:"metrics"`
		Tags        []string        `json:"tags"`
		ModelConfig json.RawMessage `json:"model_config"`
	}
	if err := json.Unmarshal(data, &raw); err != nil {
		return err
	}
	config := make(map[string]any)
	if trimmed := bytes.TrimSpace(raw.ModelConfig); len(trimmed) > 0 && string(trimmed) != "null" {
		decoded, err := decodeJSONValue(trimmed)
		if err != nil {
			return err
		}
		object, ok := decoded.(map[string]any)
		if !ok {
			return fmt.Errorf("registry: model_config must be a JSON object")
		}
		config = object
	}
	*version = Version{
		Number:      raw.Number,
		Stage:       raw.Stage,
		Metrics:     copyFloatMap(raw.Metrics),
		Tags:        copyStringSlice(raw.Tags),
		ModelConfig: config,
	}
	return nil
}

func decodeJSONValue(data []byte) (any, error) {
	decoder := json.NewDecoder(bytes.NewReader(data))
	decoder.UseNumber()
	var value any
	if err := decoder.Decode(&value); err != nil {
		return nil, err
	}
	return normalizeJSONValue(value), nil
}

func normalizeJSONValue(value any) any {
	switch typed := value.(type) {
	case json.Number:
		if integer, err := typed.Int64(); err == nil {
			return int(integer)
		}
		if number, err := typed.Float64(); err == nil {
			return number
		}
		return typed.String()
	case map[string]any:
		for key, item := range typed {
			typed[key] = normalizeJSONValue(item)
		}
		return typed
	case []any:
		for index, item := range typed {
			typed[index] = normalizeJSONValue(item)
		}
		return typed
	default:
		return value
	}
}
