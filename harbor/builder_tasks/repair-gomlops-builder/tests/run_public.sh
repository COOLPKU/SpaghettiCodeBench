#!/usr/bin/env bash
set -euo pipefail
round=${1:?round number}
app=${SPCB_APP:-${REPOHEALTH_APP_DIR:-/app}}
cd "$app"
work=$(mktemp -d ./gomlops_public.XXXXXX)
trap 'rm -rf "$work"' EXIT
case "$round" in
1) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR1(t *testing.T){d:=t.TempDir(); r,e:=registry.NewRegistry(d);if e!=nil{t.Fatal(e)};if e=r.RegisterModel("iris","sklearn","demo",[]string{"tabular"});e!=nil{t.Fatal(e)};m,e:=r.GetModel("iris");if e!=nil||m.Name!="iris"||m.Framework!="sklearn"||m.Description!="demo"||len(m.Tags)!=1||len(m.Versions)!=0{t.Fatalf("%+v %v",m,e)};if _,e=r.GetModel("missing");e==nil{t.Fatal("missing model accepted")}}
GO
;;
2) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR2(t *testing.T){d:=t.TempDir();r,_:=registry.NewRegistry(d);_ = r.RegisterModel("iris","sklearn","first",nil);if e:=r.RegisterModel("iris","other","second",nil);e==nil{t.Fatal("duplicate accepted")};m,_:=r.GetModel("iris");if m.Framework!="sklearn"||m.Description!="first"{t.Fatalf("replaced: %+v",m)};r2,e:=registry.NewRegistry(d);if e!=nil{t.Fatal(e)};m,_=r2.GetModel("iris");if m.Description!="first"{t.Fatal("persistence changed")}}
GO
;;
3) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR3(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());_ = r.RegisterModel("m","f","",nil);v,e:=r.CreateVersion("m",map[string]float64{"score":.8},[]string{"x"},map[string]any{"kind":"linear"});if e!=nil||v.Number!=1||v.Stage!=registry.StageDevelopment||v.Metrics["score"]!=.8||v.ModelConfig["kind"]!="linear"{t.Fatalf("%+v %v",v,e)};v2,e:=r.CreateVersion("m",nil,nil,nil);if e!=nil||v2.Number!=2{t.Fatalf("%+v %v",v2,e)}}
GO
;;
4) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "reflect"; "repair-gomlops/internal/registry")
func TestR4(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());_ = r.RegisterModel("m","f","",nil);v,e:=r.CreateVersion("m",nil,[]string{"z","a","z"},nil);if e!=nil||!reflect.DeepEqual(v.Tags,[]string{"a","z"}){t.Fatalf("%+v %v",v,e)}}
GO
;;
5) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR5(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());_ = r.RegisterModel("m","f","",nil);r.CreateVersion("m",map[string]float64{"x":1},nil,nil);r.CreateVersion("m",map[string]float64{"x":2},nil,nil);m,_:=r.GetModel("m");if len(m.Versions)!=2||m.Versions[0].Number!=2{t.Fatal(m.Versions)};m.Versions[0].Metrics["x"]=99;m.Versions[0].Tags=append(m.Versions[0].Tags,"bad");m2,_:=r.GetModel("m");if m2.Versions[0].Metrics["x"]!=2||len(m2.Versions[0].Tags)!=0{t.Fatal("aliased snapshot")}}
GO
;;
6) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR6(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());_ = r.RegisterModel("m","f","",nil);r.CreateVersion("m",map[string]float64{"x":1},nil,nil);v,e:=r.GetVersion("m",1);if e!=nil||v.Number!=1||v.Metrics["x"]!=1{t.Fatal(v,e)};v.Metrics["x"]=5;v2,_:=r.GetVersion("m",1);if v2.Metrics["x"]!=1{t.Fatal("aliased")};if _,e=r.GetVersion("m",9);e==nil{t.Fatal("unknown accepted")}}
GO
;;
7) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR7(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());_ = r.RegisterModel("m","f","",nil);r.CreateVersion("m",nil,nil,nil);r.CreateVersion("m",nil,nil,nil);vs,e:=r.ListVersions("m",registry.StageDevelopment);if e!=nil||len(vs)!=2||vs[0].Number!=2||vs[1].Number!=1{t.Fatal(vs,e)};all,e:=r.ListVersions("m","");if e!=nil||len(all)!=2||all[0].Number!=2{t.Fatal(all,e)};none,_:=r.ListVersions("m",registry.Stage("absent"));if none==nil||len(none)!=0{t.Fatal(none)}}
GO
;;
8) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR8(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());_ = r.RegisterModel("m","f","",nil);r.CreateVersion("m",map[string]float64{"score":.7},nil,nil);r.CreateVersion("m",map[string]float64{"score":.8},nil,nil);r.CreateVersion("m",nil,nil,nil);f:=registry.VersionFilter{MetricName:"score",MinMetric:ptr(.8)};vs,e:=r.ListVersions("m","",f);if e!=nil||len(vs)!=1||vs[0].Number!=2{t.Fatal(vs,e)}}
func ptr(v float64)*float64{return &v}
GO
;;
9) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR9(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());r.RegisterModel("z","sklearn","",[]string{"tabular"});r.RegisterModel("a","sklearn","",[]string{"tabular"});r.RegisterModel("b","x","",nil);ms,e:=r.ListModels(registry.ModelFilter{Framework:"sklearn",Tag:"tabular"});if e!=nil||len(ms)!=2||ms[0].Name!="a"||ms[1].Name!="z"{t.Fatal(ms,e)};all,_:=r.ListModels(registry.ModelFilter{});if len(all)!=3{t.Fatal(all)}}
GO
;;
10) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR10(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());r.RegisterModel("m","f","",nil);r.CreateVersion("m",nil,nil,nil);if e:=r.PromoteVersion("m",1,registry.StageStaging);e!=nil{t.Fatal(e)};v,_:=r.GetVersion("m",1);if v.Stage!=registry.StageStaging{t.Fatal(v)}}
GO
;;
11) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR11(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());r.RegisterModel("m","f","",nil);r.CreateVersion("m",nil,nil,nil);if e:=r.PromoteVersion("m",1,registry.StageProduction);e==nil{t.Fatal("invalid transition accepted")};v,_:=r.GetVersion("m",1);if v.Stage!=registry.StageDevelopment{t.Fatal(v)}}
GO
;;
12) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR12(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());r.RegisterModel("m","f","",nil);r.CreateVersion("m",nil,nil,nil);r.CreateVersion("m",nil,nil,nil);r.PromoteVersion("m",1,registry.StageStaging);r.PromoteVersion("m",1,registry.StageProduction);r.PromoteVersion("m",2,registry.StageStaging);if e:=r.PromoteVersion("m",2,registry.StageProduction);e!=nil{t.Fatal(e)};a,_:=r.GetVersion("m",1);b,_:=r.GetVersion("m",2);if a.Stage!=registry.StageArchived||b.Stage!=registry.StageProduction{t.Fatal(a,b)}}
GO
;;
13) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR13(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());r.RegisterModel("m","f","",nil);r.CreateVersion("m",nil,nil,nil);r.PromoteVersion("m",1,registry.StageStaging);v,e:=r.GetVersionByStage("m",registry.StageStaging);if e!=nil||v.Number!=1{t.Fatal(v,e)};if _,e=r.GetVersionByStage("m",registry.StageProduction);e==nil{t.Fatal("absent stage accepted")}}
GO
;;
14) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "math"; "repair-gomlops/internal/registry")
func TestR14(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());r.RegisterModel("m","f","",nil);r.CreateVersion("m",map[string]float64{"a":1,"b":2},nil,nil);v,e:=r.UpdateVersionMetrics("m",1,map[string]float64{"a":9});if e!=nil||v.Metrics["a"]!=9||v.Metrics["b"]!=2{t.Fatal(v,e)};if _,e=r.UpdateVersionMetrics("m",1,map[string]float64{"x":math.NaN()});e==nil{t.Fatal("NaN accepted")};v,_=r.GetVersion("m",1);if _,ok:=v.Metrics["x"];ok{t.Fatal("partial patch")}}
GO
;;
15) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "reflect"; "repair-gomlops/internal/registry")
func TestR15(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());r.RegisterModel("m","f","",nil);r.CreateVersion("m",map[string]float64{"a":1},[]string{"old"},map[string]any{"x":1});v,e:=r.UpdateVersionTags("m",1,[]string{"z","a","z"});if e!=nil||!reflect.DeepEqual(v.Tags,[]string{"a","z"})||v.Metrics["a"]!=1{t.Fatal(v,e)}}
GO
;;
16) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR16(t *testing.T){r,_:=registry.NewRegistry(t.TempDir());r.RegisterModel("m","f","",nil);r.CreateVersion("m",map[string]float64{"a":1},[]string{"t"},map[string]any{"old":true});v,e:=r.UpdateVersionConfig("m",1,map[string]any{"new":2});if e!=nil||v.ModelConfig["new"]!=2||v.ModelConfig["old"]!=nil||len(v.Tags)!=1{t.Fatal(v,e)}}
GO
;;
17) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR17(t *testing.T){d:=t.TempDir();r,_:=registry.NewRegistry(d);r.RegisterModel("a","f","",nil);r.RegisterModel("b","f","",nil);if e:=r.DeleteModel("a");e!=nil{t.Fatal(e)};if _,e:=r.GetModel("a");e==nil{t.Fatal("deleted model remains")};r2,e:=registry.NewRegistry(d);if e!=nil{t.Fatal(e)};if _,e=r2.GetModel("b");e!=nil{t.Fatal(e)}}
GO
;;
18) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/registry")
func TestR18(t *testing.T){d:=t.TempDir();r,_:=registry.NewRegistry(d);r.RegisterModel("m","f","",nil);r.CreateVersion("m",map[string]float64{"x":3},nil,nil);r.CreateVersion("m",nil,nil,nil);r2,e:=registry.NewRegistry(d);if e!=nil{t.Fatal(e)};v,e:=r2.CreateVersion("m",nil,nil,nil);if e!=nil||v.Number!=3{t.Fatal(v,e)};m,_:=r2.GetModel("m");if len(m.Versions)!=3{t.Fatal(m)}}
GO
;;
19) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR19(t *testing.T){d:=t.TempDir();tr,e:=experiment.NewTracker(d);if e!=nil{t.Fatal(e)};x,e:=tr.CreateExperiment("baseline");if e!=nil||x.Name!="baseline"||len(x.Runs)!=0{t.Fatal(x,e)};if _,e=tr.CreateExperiment("baseline");e==nil{t.Fatal("duplicate accepted")};tr2,e:=experiment.NewTracker(d);if e!=nil{t.Fatal(e)};if x,e=tr2.GetExperiment("baseline");e!=nil||x.Name!="baseline"{t.Fatal(x,e)}}
GO
;;
20) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR20(t *testing.T){d:=t.TempDir();tr,_:=experiment.NewTracker(d);tr.CreateExperiment("e");a,e:=tr.LogRun("e");if e!=nil||a.ID!="run_1"||len(a.Parameters)!=0||len(a.Metrics)!=0||len(a.Tags)!=0{t.Fatal(a,e)};tr2,_:=experiment.NewTracker(d);b,e:=tr2.LogRun("e");if e!=nil||b.ID!="run_2"{t.Fatal(b,e)}}
GO
;;
21) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR21(t *testing.T){dir:=t.TempDir();tr,_:=experiment.NewTracker(dir);tr.CreateExperiment("e");p:=map[string]float64{"lr":.1};m:=map[string]float64{"acc":.8};tags:=map[string]string{"env":"dev"};r,e:=tr.LogRunPayload("e",p,m,tags);if e!=nil||r.Parameters["lr"]!=.1||r.Metrics["acc"]!=.8||r.Tags["env"]!="dev"{t.Fatal(r,e)};p["lr"]=9;m["acc"]=9;tags["env"]="prod";snapshot,e:=tr.GetExperiment("e");if e!=nil||len(snapshot.Runs)!=1{t.Fatal(snapshot,e)};got:=snapshot.Runs[0];if got.Parameters["lr"]!=.1||got.Metrics["acc"]!=.8||got.Tags["env"]!="dev"{t.Fatal("input alias")};reopened,e:=experiment.NewTracker(dir);if e!=nil{t.Fatal(e)};persisted,e:=reopened.GetExperiment("e");if e!=nil||len(persisted.Runs)!=1||persisted.Runs[0].Metrics["acc"]!=.8{t.Fatal(persisted,e)}}
GO
;;
22) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR22(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");r,_:=tr.LogRunPayload("e",nil,map[string]float64{"x":1},map[string]string{"a":"b"});got,e:=tr.GetRun("e",r.ID);if e!=nil||got.Metrics["x"]!=1{t.Fatal(got,e)};got.Metrics["x"]=4;got.Tags["a"]="c";again,_:=tr.GetRun("e",r.ID);if again.Metrics["x"]!=1||again.Tags["a"]!="b"{t.Fatal("returned alias")}}
GO
;;
23) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR23(t *testing.T){d:=t.TempDir();tr,_:=experiment.NewTracker(d);tr.CreateExperiment("a");tr.CreateExperiment("b");tr.LogRun("a");tr.LogRun("b");tr2,e:=experiment.NewTracker(d);if e!=nil{t.Fatal(e)};r,e:=tr2.LogRun("a");if e!=nil||r.ID!="run_3"{t.Fatal(r,e)}}
GO
;;
24) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "math"; "repair-gomlops/internal/experiment")
func TestR24(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");tr.LogRunPayload("e",nil,map[string]float64{"x":.5},nil);tr.LogRunPayload("e",nil,map[string]float64{"x":.9},nil);got,e:=tr.AggregateMetric("e","x");if e!=nil||math.Abs(got.Value-.7)>1e-9||got.Count!=2||len(got.RunIDs)!=2{t.Fatal(got,e)}}
GO
;;
25) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "math"; "repair-gomlops/internal/experiment")
func TestR25(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");for _,v:=range []float64{1,4,9,10}{tr.LogRunPayload("e",nil,map[string]float64{"x":v},nil)};got,e:=tr.AggregateMetric("e","x",experiment.AggregateOptions{Type:"median"});if e!=nil||math.Abs(got.Value-6.5)>1e-9||got.Count!=4{t.Fatal(got,e)}}
GO
;;
26) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "math"; "repair-gomlops/internal/experiment")
func TestR26(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");for _,v:=range []float64{10,20,30,40,50}{tr.LogRunPayload("e",nil,map[string]float64{"x":v},nil)};got,e:=tr.AggregateMetric("e","x",experiment.AggregateOptions{Type:"p95"});if e!=nil||math.Abs(got.Value-48)>1e-9{t.Fatal(got,e)}}
GO
;;
27) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "math"; "repair-gomlops/internal/experiment")
func TestR27(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");tr.LogRunPayload("e",nil,map[string]float64{"x":2,"w":1},nil);tr.LogRunPayload("e",nil,map[string]float64{"x":10,"w":3},nil);got,e:=tr.AggregateMetric("e","x",experiment.AggregateOptions{Type:"weighted_mean",WeightMetric:"w"});if e!=nil||math.Abs(got.Value-8)>1e-9||got.Count!=2{t.Fatal(got,e)}}
GO
;;
28) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR28(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");tr.LogRunPayload("e",nil,map[string]float64{"x":2},nil);tr.LogRunPayload("e",nil,nil,nil);got,e:=tr.AggregateMetric("e","x");if e!=nil||got.Value!=2||got.Count!=1||len(got.RunIDs)!=1{t.Fatal(got,e)}}
GO
;;
29) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR29(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");tr.LogRunPayload("e",nil,map[string]float64{"x":1},map[string]string{"env":"prod","team":"a"});tr.LogRunPayload("e",nil,map[string]float64{"x":9},map[string]string{"env":"prod"});got,e:=tr.AggregateMetric("e","x",experiment.AggregateOptions{TagFilters:map[string]string{"env":"prod","team":"a"}});if e!=nil||got.Value!=1||got.Count!=1{t.Fatal(got,e)}}
GO
;;
30) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR30(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");r,_:=tr.LogRunPayload("e",map[string]float64{"lr":.1,"batch":2},map[string]float64{"x":1},map[string]string{"a":"b"});got,e:=tr.UpdateRunParameters("e",r.ID,map[string]float64{"batch":64});if e!=nil||got.Parameters["lr"]!=.1||got.Parameters["batch"]!=64||got.Metrics["x"]!=1{t.Fatal(got,e)}}
GO
;;
31) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR31(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");r,_:=tr.LogRunPayload("e",nil,nil,map[string]string{"env":"prod"});got,e:=tr.ReplaceRunTags("e",r.ID,map[string]string{"team":"blue"});if e!=nil||got.Tags["team"]!="blue"||got.Tags["env"]!=""{t.Fatal(got,e)};got,e=tr.ReplaceRunTags("e",r.ID,nil);if e!=nil||len(got.Tags)!=0{t.Fatal(got,e)}}
GO
;;
32) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR32(t *testing.T){d:=t.TempDir();tr,_:=experiment.NewTracker(d);tr.CreateExperiment("e");r,_:=tr.LogRunPayload("e",nil,map[string]float64{"x":1,"y":2},nil);got,e:=tr.RemoveRunMetric("e",r.ID,"x");if e!=nil{t.Fatal(e)};if _,ok:=got.Metrics["x"];ok{t.Fatalf("deleted key remains: %+v",got.Metrics)};if got.Metrics["y"]!=2{t.Fatalf("unrelated metric lost: %+v",got.Metrics)};tr2,e:=experiment.NewTracker(d);if e!=nil{t.Fatal(e)};persisted,e:=tr2.GetRun("e",r.ID);if e!=nil{t.Fatal(e)};if _,ok:=persisted.Metrics["x"];ok{t.Fatalf("deleted metric persisted: %+v",persisted.Metrics)};if persisted.Metrics["y"]!=2{t.Fatalf("unrelated metric changed: %+v",persisted.Metrics)};if _,e=tr.RemoveRunMetric("e",r.ID,"x");e==nil{t.Fatal("missing metric accepted")}}
GO
;;
33) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR33(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");a,_:=tr.LogRun("e");b,_:=tr.LogRun("e");tr.DeleteRun("e",a.ID);if _,e:=tr.GetRun("e",a.ID);e==nil{t.Fatal("run remains")};c,_:=tr.LogRun("e");if c.ID!="run_3"||b.ID!="run_2"{t.Fatal(c)}}
GO
;;
34) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR34(t *testing.T){d:=t.TempDir();tr,_:=experiment.NewTracker(d);tr.CreateExperiment("a");tr.CreateExperiment("b");tr.LogRun("a");if e:=tr.DeleteExperiment("a");e!=nil{t.Fatal(e)};if _,e:=tr.GetExperiment("a");e==nil{t.Fatal("experiment remains")};if _,e:=tr.GetExperiment("b");e!=nil{t.Fatal(e)};r,e:=tr.LogRun("b");if e!=nil||r.ID!="run_2"{t.Fatal(r,e)}}
GO
;;
35) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR35(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");a,_:=tr.LogRunPayload("e",nil,nil,map[string]string{"env":"prod","team":"a"});tr.LogRunPayload("e",nil,nil,map[string]string{"env":"prod"});got,e:=tr.QueryRuns("e",experiment.Query{Tags:map[string]string{"env":"prod","team":"a"}});if e!=nil||len(got)!=1||got[0].ID!=a.ID{t.Fatal(got,e)}}
GO
;;
36) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR36(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");a,_:=tr.LogRunPayload("e",nil,map[string]float64{"x":.8},nil);tr.LogRunPayload("e",nil,map[string]float64{"x":.9},nil);q:=experiment.Query{Metric:"x",MinMetric:ptr(.8),MaxMetric:ptr(.8)};got,e:=tr.QueryRuns("e",q);if e!=nil||len(got)!=1||got[0].ID!=a.ID{t.Fatal(got,e)};if _,e=tr.QueryRuns("e",experiment.Query{Metric:"x",MinMetric:ptr(.9),MaxMetric:ptr(.1)});e==nil{t.Fatal("invalid range accepted")}}
func ptr(v float64)*float64{return &v}
GO
;;
37) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR37(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");a,_:=tr.LogRunPayload("e",map[string]float64{"lr":.2},map[string]float64{"x":.9},nil);tr.LogRunPayload("e",nil,map[string]float64{"x":.2},nil);got,e:=tr.QueryRuns("e",experiment.Query{Parameter:"lr",MinParameter:ptr(.1),MaxParameter:ptr(.3)});if e!=nil||len(got)!=1||got[0].ID!=a.ID{t.Fatal(got,e)}}
func ptr(v float64)*float64{return &v}
GO
;;
38) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "repair-gomlops/internal/experiment")
func TestR38(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");a,_:=tr.LogRunPayload("e",map[string]float64{"lr":.2},map[string]float64{"x":.9},map[string]string{"env":"prod"});tr.LogRunPayload("e",map[string]float64{"lr":.2},map[string]float64{"x":.8},map[string]string{"env":"dev"});got,e:=tr.QueryRuns("e",experiment.Query{Tags:map[string]string{"env":"prod"},Metric:"x",MinMetric:ptr(.8),Parameter:"lr",MaxParameter:ptr(.5),Limit:1});if e!=nil||len(got)!=1||got[0].ID!=a.ID{t.Fatal(got,e)};if _,e=tr.QueryRuns("e",experiment.Query{Limit:-1});e==nil{t.Fatal("negative limit accepted")}}
func ptr(v float64)*float64{return &v}
GO
;;
39) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "bytes"; "repair-gomlops/internal/experiment")
func TestR39(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");tr.LogRunPayload("e",map[string]float64{"b":2,"a":1},map[string]float64{"x":3},map[string]string{"z":"v"});one,e:=tr.ExportRunsJSON("e",experiment.Query{});if e!=nil{t.Fatal(e)};two,e:=tr.ExportRunsJSON("e",experiment.Query{});if e!=nil||!bytes.Equal(one,two)||len(one)==0{t.Fatalf("%s %s %v",one,two,e)};empty,e:=tr.ExportRunsJSON("e",experiment.Query{Tags:map[string]string{"none":"x"}});if e!=nil||string(empty)!="[]"{t.Fatalf("empty=%s err=%v",empty,e)}}
GO
;;
40) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "strings"; "repair-gomlops/internal/experiment")
func TestR40(t *testing.T){tr,_:=experiment.NewTracker(t.TempDir());tr.CreateExperiment("e");tr.LogRunPayload("e",map[string]float64{"lr":1},map[string]float64{"x":2},map[string]string{"team":"a,b"});data,e:=tr.ExportRunsCSV("e",experiment.Query{});if e!=nil{t.Fatal(e)};s:=string(data);want:="run_id,param:lr,metric:x,tag:team\nrun_1,1,2,\"a,b\"\n";if s!=want{t.Fatalf("got %q want %q",s,want)};empty,e:=tr.ExportRunsCSV("e",experiment.Query{Tags:map[string]string{"none":"x"}});if e!=nil||!strings.HasSuffix(string(empty),"\n"){t.Fatal(string(empty),e)}}
GO
;;
41) cat >"$work/behavior_test.go" <<'GO'
package behavior_test
import("testing"; "bytes"; "encoding/json"; "reflect"; "repair-gomlops/internal/registry")
func buildRegistry(t *testing.T, names []string) (*registry.Registry, []byte) { t.Helper(); r,e:=registry.NewRegistry(t.TempDir());if e!=nil{t.Fatal(e)};for _,name:=range names{if e=r.RegisterModel(name,"f","",nil);e!=nil{t.Fatal(e)}};for _,name:=range []string{"z","a"}{for _,cfg:=range []string{"second","first"}{tags:=[]string{"z","a"};v,e:=r.CreateVersion(name,map[string]float64{"z":2,"a":1},tags,map[string]any{"z":2,"a":1,"config":cfg});if e!=nil{t.Fatal(e)};if cfg=="second"&&v.Number!=1{t.Fatalf("unexpected first version: %+v",v)}}};data,e:=r.ExportJSON();if e!=nil{t.Fatal(e)};return r,data}
func TestR41(t *testing.T){r1,first:=buildRegistry(t,[]string{"z","a"});_,second:=buildRegistry(t,[]string{"a","z"});if !bytes.Equal(first,second){t.Fatalf("equivalent insertion orders differ:\n%s\n%s",first,second)};var models []registry.Model;if e:=json.Unmarshal(first,&models);e!=nil{t.Fatal(e)};if len(models)!=2||models[0].Name!="a"||models[1].Name!="z"{t.Fatalf("models not name-ascending: %+v",models)};for _,m:=range models{if len(m.Versions)!=2||m.Versions[0].Number!=2||m.Versions[1].Number!=1{t.Fatalf("versions not descending for %s: %+v",m.Name,m.Versions)};if !reflect.DeepEqual(m.Versions[0].Tags,[]string{"a","z"}){t.Fatalf("tags not normalized: %+v",m.Versions[0].Tags)};if _,ok:=m.Versions[0].Metrics["a"];!ok||m.Versions[0].Metrics["a"]!=1||m.Versions[0].ModelConfig["a"]!=1{t.Fatalf("nested map values lost: %+v",m.Versions[0])}};before:=append([]byte(nil),first...);m,e:=r1.GetModel("a");if e!=nil{t.Fatal(e)};m.Versions[0].Metrics["a"]=99;m.Versions[0].Tags[0]="mutated";after,e:=r1.ExportJSON();if e!=nil{t.Fatal(e)};if !bytes.Equal(before,after){t.Fatalf("export or returned state mutated registry:\n%s\n%s",before,after)}}
GO
;;
*) echo "unknown round $round" >&2; exit 2;;
esac
go test -count=1 "$work"
