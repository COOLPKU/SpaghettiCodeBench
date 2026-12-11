#!/usr/bin/env bash
# Behavioral C harness shared by each public round and cumulative acceptance.
set -euo pipefail
APP=${REPOHEALTH_APP_DIR:-${SPCB_APP:-/app}}
ROUND=${ROUND_ID:?ROUND_ID is required}
CC=${CC:-cc}
export LC_ALL=C
make -C "$APP" -s libnumsim.a
compile_run() {
  local body="$1"
  cat > /tmp/sparse_pde_case.c <<EOF
#include <math.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sparse_pde.h"
#define OK(x) do { if (!(x)) { fprintf(stderr,"failed:%s:%d\\n",#x,__LINE__); return 1; } } while (0)
#define NEAR(x,y,e) (fabs((x)-(y)) <= (e))
$body
EOF
  "$CC" -std=c99 -Wall -Wextra -Werror -I"$APP/include" /tmp/sparse_pde_case.c "$APP/libnumsim.a" -lm -o /tmp/sparse_pde_case
  /tmp/sparse_pde_case
}
case "$ROUND" in
01)
compile_run '
int main(void) { Coo *a=coo_create(1,2); OK(a); OK(coo_add(a,0,1,3.0)==0); OK(a->nnz==1 && a->row[0]==0 && a->col[0]==1 && a->values[0]==3.0); OK(coo_add(a,1,0,1.0)!=0); coo_destroy(a); a=coo_create(0,0); OK(a); coo_destroy(a); return 0; }'
;;
02)
compile_run '
int main(void) { Coo *a=coo_create(1,2); double v=99; OK(a&&coo_add(a,0,1,2)==0&&coo_add(a,0,1,-.5)==0); OK(a->nnz==1&&coo_get(a,0,1,&v)==0&&NEAR(v,1.5,1e-12)); OK(coo_add(a,0,1,-1.5)==0&&coo_get(a,0,1,&v)==0&&v==0); coo_destroy(a); return 0; }'
;;
03)
compile_run '
int main(void) { Coo *a=coo_create(1,1); double v=7; OK(a); OK(coo_add(a,-1,0,1)!=0&&coo_add(a,0,1,1)!=0&&coo_add(a,0,0,NAN)!=0&&coo_add(a,0,0,INFINITY)!=0); OK(a->nnz==0&&coo_get(a,0,0,&v)!=0&&v==7); OK(coo_add(a,0,0,2)==0); coo_destroy(a); return 0; }'
;;
04)
compile_run '
int main(void) { Coo *a=coo_create(2,3); OK(a); OK(coo_add(a,1,2,4)==0&&coo_add(a,0,1,2)==0&&coo_add(a,1,0,-1)==0&&coo_add(a,1,0,1)==0); Csr *s=coo_to_csr(a); OK(s&&s->rows==2&&s->cols==3&&s->nnz==2&&s->row_ptr[0]==0&&s->row_ptr[1]==1&&s->row_ptr[2]==2&&s->col_indices[0]==1&&s->col_indices[1]==2); coo_destroy(a); OK(s->values[0]==2&&s->values[1]==4); csr_destroy(s); return 0; }'
;;
05)
compile_run '
int main(void) { Csr *s=csr_create(3,2,0); OK(s&&csr_validate(s)==0&&s->row_ptr[0]==0&&s->row_ptr[3]==0); csr_destroy(s); s=csr_create(1,1,1); OK(s); s->row_ptr[1]=2; OK(csr_validate(s)!=0); csr_destroy(s); return 0; }'
;;
06)
compile_run '
int main(void) { Coo *a=coo_create(2,3); OK(a&&coo_add(a,0,2,-4)==0&&coo_add(a,1,0,2)==0); Csr *s=coo_to_csr(a); double v=8; OK(s&&csr_get(s,0,2,&v)==0&&v==-4&&csr_get(s,0,1,&v)==0&&v==0&&csr_get(s,-1,0,&v)!=0); csr_destroy(s); coo_destroy(a); return 0; }'
;;
07)
compile_run '
int main(void) { Coo *a=coo_create(2,3); double x[]={1,2,3},y[]={99,99}; OK(a&&coo_add(a,0,0,2)==0&&coo_add(a,0,2,-1)==0&&coo_add(a,1,1,3)==0&&coo_add(a,1,2,4)==0); Csr*s=coo_to_csr(a); OK(s&&csr_matvec(s,x,y)==0&&NEAR(y[0],-1,1e-12)&&NEAR(y[1],18,1e-12)); csr_destroy(s);coo_destroy(a);return 0; }'
;;
08)
compile_run '
int main(void) { Coo*a=coo_create(2,3); OK(a&&coo_add(a,0,2,4)==0&&coo_add(a,1,0,-2)==0); Csr*s=coo_to_csr(a),*t; OK(s&&(t=csr_transpose(s))!=NULL&&t->rows==3&&t->cols==2&&t->nnz==2); double x[]={3,5},y[]={0,0,0}; OK(csr_matvec(t,x,y)==0&&y[0]==-10&&y[2]==12); csr_destroy(t);csr_destroy(s);coo_destroy(a);return 0; }'
;;
09)
compile_run '
int main(void) { double a[]={1,-2},b[]={3,4},d,n; OK(vec_dot(2,a,b,&d)==0&&d==-5&&vec_norm2(2,b,&n)==0&&n==5); OK(vec_norm2(0,NULL,&n)==0&&n==0&&vec_dot(2,a,NULL,&d)!=0); return 0; }'
;;
10)
compile_run '
int main(void) { Coo*a=coo_create(2,2); double x[]={1,2},b[]={1,3},r[]={9,9},q; OK(a&&coo_add(a,0,0,1)==0&&coo_add(a,1,1,1)==0); Csr*s=coo_to_csr(a); OK(s&&csr_residual(s,x,b,r)==0&&r[0]==0&&r[1]==1&&relative_l2_residual(2,r,b,&q)==0&&NEAR(q,1/sqrt(10),1e-12)); csr_destroy(s);coo_destroy(a);return 0; }'
;;
11)
compile_run '
int main(void) { Coo*a=coo_create(2,3); OK(a&&coo_add(a,0,0,4)==0&&coo_add(a,1,2,8)==0); Csr*s=coo_to_csr(a); double d[]={9,9}; OK(s&&csr_diagonal(s,d)==0&&d[0]==4&&d[1]==0); csr_destroy(s);coo_destroy(a);return 0; }'
;;
12)
compile_run '
int main(void) { Coo*a=coo_create(2,2); int yes=0;OK(a&&coo_add(a,0,0,1)==0&&coo_add(a,1,1,1)==0&&coo_add(a,0,1,2)==0&&coo_add(a,1,0,2.001)==0);Csr*s=coo_to_csr(a);OK(s&&csr_is_symmetric(s,.0001,&yes)==0&&!yes&&csr_is_symmetric(s,.01,&yes)==0&&yes);csr_destroy(s);coo_destroy(a);return 0; }'
;;
13)
cat >/tmp/m13.mtx <<'EOF'
%%MatrixMarket matrix coordinate real general
% comment
2 3 3
1 3 4
2 1 -2
2 3 1
EOF
compile_run '
int main(void) { Csr*s=mm_read_csr("/tmp/m13.mtx"); double v;OK(s&&s->rows==2&&s->cols==3&&s->nnz==3&&csr_get(s,1,0,&v)==0&&v==-2);csr_destroy(s);OK(mm_read_csr("/tmp/nope") == NULL);return 0; }'
;;
14)
cat >/tmp/m14.mtx <<'EOF'
%%MatrixMarket matrix coordinate real symmetric
2 2 2
1 1 2
2 1 -1
EOF
compile_run '
int main(void) { Csr*s=mm_read_csr("/tmp/m14.mtx");double v;OK(s&&s->nnz==3&&csr_get(s,0,1,&v)==0&&v==-1&&csr_get(s,1,0,&v)==0&&v==-1);csr_destroy(s);return 0; }'
;;
15)
cat >/tmp/v15.mtx <<'EOF'
%%MatrixMarket matrix array real general
% comment
3 1
1
-2
4.5
EOF
compile_run '
int main(void) {double*v=NULL;size_t n=0;OK(mm_read_vector("/tmp/v15.mtx",&v,&n)==0&&n==3&&v[0]==1&&v[1]==-2&&v[2]==4.5);free(v);return 0;}'
;;
16)
compile_run '
int main(void) {Coo*a=coo_create(2,2);OK(a&&coo_add(a,0,1,-2)==0&&coo_add(a,1,1,3)==0);Csr*s=coo_to_csr(a);OK(s&&mm_write_csr("/tmp/w16.mtx",s)==0);double*v=(double[]){1,2};OK(mm_write_vector("/tmp/w16v.mtx",2,v)==0);Csr*t=mm_read_csr("/tmp/w16.mtx");size_t n;double*r;OK(t&&t->nnz==2&&mm_read_vector("/tmp/w16v.mtx",&r,&n)==0&&n==2&&r[1]==2);free(r);csr_destroy(t);csr_destroy(s);coo_destroy(a);return 0;}'
;;
17)
compile_run '
int main(void) { Csr*s=diffusion_1d(3,.5); double v; OK(s&&s->rows==3&&s->nnz==7&&csr_get(s,0,0,&v)==0&&NEAR(v,8,1e-12)&&csr_get(s,0,1,&v)==0&&NEAR(v,-4,1e-12)); csr_destroy(s); OK(diffusion_1d(1,0)==NULL); return 0; }'
;;
18)
compile_run '
int main(void) { size_t k,i,j; OK(grid_index(3,4,2,1,&k)==0&&k==9&&grid_coords(3,4,9,&i,&j)==0&&i==2&&j==1); OK(grid_index(3,4,-1,0,&k)!=0&&grid_coords(3,4,12,&i,&j)!=0); return 0; }'
;;
19)
compile_run '
int main(void) { double f[9]={0,1,2,3,4,5,6,7,8},*b=NULL,v; Csr*s=NULL; OK(poisson_interior(3,3,1,2,f,&s,&b)==0&&s&&b&&b[4]==4&&csr_get(s,4,4,&v)==0&&NEAR(v,2.5,1e-12)&&csr_get(s,4,1,&v)==0&&NEAR(v,-1,1e-12)); free(b);csr_destroy(s);return 0; }'
;;
20)
compile_run '
int main(void) { double l[4]={1,2,3,4},q; BoundarySpec*s=boundary_create(3,4); OK(s&&boundary_set_dirichlet(s,BOUNDARY_LEFT,l,4)==0); l[0]=99; OK(boundary_get_value(s,BOUNDARY_LEFT,0,&q)==0&&q==1); boundary_destroy(s);return 0; }'
;;
21)
compile_run '
int main(void) { Coo*a=coo_create(2,2);double b[]={2,3},*q,v;OK(a&&coo_add(a,0,0,4)==0&&coo_add(a,0,1,1)==0&&coo_add(a,1,0,1)==0&&coo_add(a,1,1,2)==0);Csr*s=coo_to_csr(a),*t=NULL;OK(s&&csr_apply_dirichlet_row(s,0,5,&t,b,&q)==0&&csr_get(t,0,0,&v)==0&&v==1&&csr_get(t,0,1,&v)==0&&v==0&&q[0]==5&&b[0]==2);free(q);csr_destroy(t);csr_destroy(s);coo_destroy(a);return 0;}'
;;
22)
compile_run '
int main(void) { Coo*a=coo_create(2,2);double b[]={2,3},*q,v;OK(a&&coo_add(a,0,0,2)==0&&coo_add(a,0,1,-1)==0&&coo_add(a,1,0,-1)==0&&coo_add(a,1,1,2)==0);Csr*s=coo_to_csr(a),*t=NULL;OK(s&&csr_apply_dirichlet_eliminate(s,0,3,1e-12,&t,b,&q)==0&&csr_get(t,1,0,&v)==0&&v==0&&q[1]==6);free(q);csr_destroy(t);csr_destroy(s);coo_destroy(a);return 0;}'
;;
23)
compile_run '
int main(void) {double q[4]={-1,0,1,2};BoundarySpec*s=boundary_create(3,4);OK(s&&boundary_set_neumann(s,BOUNDARY_LEFT,q,4,1.0)==0&&boundary_get_type(s,BOUNDARY_LEFT)==BOUNDARY_NEUMANN);boundary_destroy(s);return 0;}'
;;
24)
compile_run '
int main(void) { double q[3]={2,2,2},qr[3]={-2,-2,-2},src[9]={0},*b=NULL,*qout=NULL,v; BoundarySpec*sp=boundary_create(3,3); Csr*a=NULL,*t=NULL; OK(sp&&boundary_set_neumann(sp,BOUNDARY_LEFT,q,3,.5)==0&&poisson_interior(3,3,.5,.25,src,&a,&b)==0&&csr_apply_neumann_side(a,b,sp,BOUNDARY_LEFT,&t,&qout)==0); OK(csr_get(t,1,1,&v)==0&&v==1&&csr_get(t,1,4,&v)==0&&v==-1&&qout[1]==1); csr_destroy(t);t=NULL;free(qout);qout=NULL;boundary_destroy(sp);sp=boundary_create(3,3);OK(sp&&boundary_set_neumann(sp,BOUNDARY_RIGHT,qr,3,.5)==0&&csr_apply_neumann_side(a,b,sp,BOUNDARY_RIGHT,&t,&qout)==0);OK(csr_get(t,7,7,&v)==0&&v==1&&csr_get(t,7,4,&v)==0&&v==-1&&qout[7]==-1);boundary_destroy(sp);free(qout);free(b);csr_destroy(t);csr_destroy(a);return 0; }'
;;
25)
compile_run '
int main(void) { double z[3]={0,0,0},src[9]={0},*b=NULL,*qout=NULL,v; BoundarySpec*sp=boundary_create(3,3); Csr*a=NULL,*t=NULL; OK(sp&&boundary_set_dirichlet(sp,BOUNDARY_LEFT,z,3)==0&&boundary_set_dirichlet(sp,BOUNDARY_RIGHT,z,3)==0&&boundary_set_dirichlet(sp,BOUNDARY_BOTTOM,z,3)==0&&boundary_set_neumann(sp,BOUNDARY_TOP,z,3,1)==0&&poisson_interior(3,3,1,1,src,&a,&b)==0&&poisson_apply_boundaries(3,3,a,b,sp,&t,&qout)==0); OK(csr_get(t,0,0,&v)==0&&v==1&&csr_get(t,4,4,&v)==0&&v==4); free(qout);free(b);csr_destroy(t);csr_destroy(a);boundary_destroy(sp);return 0; }'
;;
26)
compile_run '
int main(void) {double src[9]={0},*b=NULL;BoundarySpec*s=boundary_create(3,3);Csr*a=NULL;double z[3]={0};OK(s&&boundary_set_dirichlet(s,BOUNDARY_LEFT,z,3)==0&&boundary_set_dirichlet(s,BOUNDARY_RIGHT,z,3)==0&&boundary_set_dirichlet(s,BOUNDARY_BOTTOM,z,3)==0&&boundary_set_dirichlet(s,BOUNDARY_TOP,z,3)==0&&poisson_assemble(3,3,0,2,0,2,src,s,&a,&b)==0&&a&&b&&csr_validate(a)==0);double v;OK(csr_get(a,4,4,&v)==0&&NEAR(v,4,1e-12)&&csr_get(a,4,1,&v)==0&&v==0);free(b);csr_destroy(a);boundary_destroy(s);return 0;}'
;;
27)
compile_run '
int main(void) {SolveOptions o;OK(solve_options_init(.001,0,&o)==0&&o.max_iterations==0&&o.tolerance==.001);return 0;}'
;;
28)
compile_run '
int main(void) {Coo*a=coo_create(2,2);double b[]={1,0},x[]={0,0},out[2];OK(a&&coo_add(a,0,0,2)==0&&coo_add(a,0,1,-1)==0&&coo_add(a,1,0,-1)==0&&coo_add(a,1,1,2)==0);Csr*s=coo_to_csr(a);OK(s&&jacobi_step(s,b,x,1,out)==0&&NEAR(out[0],.5,1e-12)&&NEAR(out[1],0,1e-12));csr_destroy(s);coo_destroy(a);return 0;}'
;;
29)
compile_run '
int main(void) {Coo*a=coo_create(2,2);double b[]={2,3};SolveOptions o;SolveReport r;OK(a&&coo_add(a,0,0,1)==0&&coo_add(a,1,1,1)==0&&solve_options_init(1e-12,2,&o)==0);Csr*s=coo_to_csr(a);OK(s&&solve_jacobi(s,b,&o,&r)==0&&r.converged&&r.iterations==1&&r.history_length==2&&NEAR(r.solution[0],2,1e-12));solve_report_destroy(&r);csr_destroy(s);coo_destroy(a);return 0;}'
;;
30)
compile_run '
int main(void) {Coo*a=coo_create(2,2);double r[]={2,8},z[2];OK(a&&coo_add(a,0,0,2)==0&&coo_add(a,1,1,4)==0);Csr*s=coo_to_csr(a);OK(s&&jacobi_precondition(s,r,z)==0&&z[0]==1&&z[1]==2);csr_destroy(s);coo_destroy(a);return 0;}'
;;
31)
compile_run '
int main(void) {Coo*a=coo_create(2,2);double b[]={1,2};SolveOptions o;CgState st;OK(a&&coo_add(a,0,0,1)==0&&coo_add(a,1,1,1)==0&&solve_options_init(1e-8,3,&o)==0);Csr*s=coo_to_csr(a);OK(s&&cg_init(s,b,&o,PRECOND_NONE,&st)==0&&st.iteration==0&&st.rho==5&&st.x[0]==0&&st.r[1]==2);cg_state_destroy(&st);csr_destroy(s);coo_destroy(a);return 0;}'
;;
32)
compile_run '
int main(void) {Coo*a=coo_create(2,2);double b[]={1,2};SolveOptions o;CgState st;OK(a&&coo_add(a,0,0,1)==0&&coo_add(a,1,1,1)==0&&solve_options_init(1e-8,3,&o)==0);Csr*s=coo_to_csr(a);OK(s&&cg_init(s,b,&o,PRECOND_NONE,&st)==0&&cg_step(&st)==0&&st.iteration==1&&NEAR(st.x[1],2,1e-12)&&NEAR(st.r[0],0,1e-12));cg_state_destroy(&st);csr_destroy(s);coo_destroy(a);return 0;}'
;;
33)
compile_run '
int main(void) {Coo*a=coo_create(2,2);double b[]={1,2};SolveOptions o;SolveReport r;OK(a&&coo_add(a,0,0,1)==0&&coo_add(a,1,1,1)==0&&solve_options_init(1e-12,3,&o)==0);Csr*s=coo_to_csr(a);OK(s&&solve_cg(s,b,&o,PRECOND_NONE,&r)==0&&r.converged&&r.iterations==1&&NEAR(r.solution[1],2,1e-12));solve_report_destroy(&r);csr_destroy(s);coo_destroy(a);return 0;}'
;;
34)
compile_run '
int main(void) {Coo*a=coo_create(1,1);double b[]={2};SolveOptions o;SolveReport r;OK(a&&coo_add(a,0,0,1)==0&&solve_options_init(1e-12,0,&o)==0);Csr*s=coo_to_csr(a);OK(s&&solve_cg(s,b,&o,PRECOND_NONE,&r)==0&&r.iterations==0&&NEAR(r.final_residual,1,1e-12));solve_report_destroy(&r);csr_destroy(s);coo_destroy(a);return 0;}'
;;
35)
cat >/tmp/mm35.mtx <<'EOF'
%%MatrixMarket matrix coordinate real general
2 2 2
1 1 1
2 2 1
EOF
cat >/tmp/rhs35.mtx <<'EOF'
%%MatrixMarket matrix array real general
2 1
2
3
EOF
make -C "$APP" -s numsim
"$APP/numsim" sparse-solve --input /tmp/mm35.mtx --rhs /tmp/rhs35.mtx --solver cg --precond none --tol 1e-10 --maxiter 3 >/tmp/stdout35
if "$APP/numsim" sparse-solve --input /tmp/mm35.mtx --rhs /tmp/rhs35.mtx --solver cg --precond none --tol 0 --maxiter 3 >/tmp/bad-stdout35 2>/tmp/bad-stderr35; then exit 1; fi
;;
36)
cat >/tmp/src36.mtx <<'EOF'
%%MatrixMarket matrix array real general
9 1
0
0
0
0
0
0
0
0
0
EOF
for side in left right bottom top; do cat >"/tmp/$side-36.mtx" <<'EOF'
%%MatrixMarket matrix array real general
3 1
0
0
0
EOF
done
make -C "$APP" -s numsim
"$APP/numsim" poisson --nx 3 --ny 3 --x0 0 --x1 1 --y0 0 --y1 1 --source /tmp/src36.mtx --bc-left dirichlet:/tmp/left-36.mtx --bc-right dirichlet:/tmp/right-36.mtx --bc-bottom dirichlet:/tmp/bottom-36.mtx --bc-top dirichlet:/tmp/top-36.mtx --solver jacobi --tol 1e-10 --maxiter 10 >/tmp/stdout36
if "$APP/numsim" poisson --nx 3 --ny 3 --x0 0 --x1 1 --y0 0 --y1 1 --source /tmp/src36.mtx --bc-left dirichlet:/tmp/src36.mtx --bc-right dirichlet:/tmp/right-36.mtx --bc-bottom dirichlet:/tmp/bottom-36.mtx --bc-top dirichlet:/tmp/top-36.mtx --solver jacobi --tol 1e-10 --maxiter 10 >/tmp/bad-stdout36 2>/tmp/bad-stderr36; then exit 1; fi
;;
37)
cat >/tmp/mm37.mtx <<'EOF'
%%MatrixMarket matrix coordinate real general
1 1 1
1 1 1
EOF
cat >/tmp/rhs37.mtx <<'EOF'
%%MatrixMarket matrix array real general
1 1
1
EOF
make -C "$APP" -s numsim
OUT=$("$APP/numsim" sparse-solve --input /tmp/mm37.mtx --rhs /tmp/rhs37.mtx --solver cg --precond none --tol 1e-10 --maxiter 1)
mapfile -t REPORT <<< "$OUT"
test "${#REPORT[@]}" -eq 4
test "${REPORT[0]}" = 'converged: yes'
test "${REPORT[1]}" = 'iterations: 1'
printf '%s\n' "${REPORT[2]}" | grep -Eq '^residual: [+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)[eE][+-]?[0-9]+$'
printf '%s\n' "${REPORT[3]}" | grep -Eq '^reason: .+$'
;;
38)
cat >/tmp/m38.mtx <<'EOF'
%%MatrixMarket matrix coordinate real general
1 1 1
1 1 1
EOF
cat >/tmp/v38.mtx <<'EOF'
%%MatrixMarket matrix array real general
1 1
2
EOF
make -C "$APP" -s numsim
rm -f /tmp/out38.mtx
"$APP/numsim" sparse-solve --input /tmp/m38.mtx --rhs /tmp/v38.mtx --solver cg --precond none --tol 1e-10 --maxiter 2 --output /tmp/out38.mtx >/tmp/stdout38
grep -q '^%%MatrixMarket matrix array real general$' /tmp/out38.mtx
compile_run '
int main(void) {double *v=NULL;size_t n=0;OK(mm_read_vector("/tmp/out38.mtx",&v,&n)==0&&n==1&&NEAR(v[0],2,1e-12));free(v);return 0;}'
;;
39)
cat >/tmp/m39.mtx <<'EOF'
%%MatrixMarket matrix coordinate real general
1 1 1
1 1 1
EOF
cat >/tmp/v39.mtx <<'EOF'
%%MatrixMarket matrix array real general
1 1
2
EOF
make -C "$APP" -s numsim
rm -f /tmp/h39 /tmp/h39-repeat
"$APP/numsim" sparse-solve --input /tmp/m39.mtx --rhs /tmp/v39.mtx --solver cg --precond none --tol 1e-10 --maxiter 2 --history /tmp/h39 >/tmp/stdout39
grep -q '^iterations: 1$' /tmp/stdout39
compile_run '
int main(void) {FILE *f=fopen("/tmp/h39","r");char line[256],extra;double r;size_t n=0;OK(f);while(fgets(line,sizeof line,f)){OK(n<2&&sscanf(line,"%lf %c",&r,&extra)==1&&isfinite(r));OK(NEAR(r,n==0?1:0,1e-12));++n;}OK(!ferror(f)&&n==2);OK(fclose(f)==0);return 0;}'
"$APP/numsim" sparse-solve --input /tmp/m39.mtx --rhs /tmp/v39.mtx --solver cg --precond none --tol 1e-10 --maxiter 2 --history /tmp/h39-repeat >/tmp/stdout39-repeat
cmp /tmp/h39 /tmp/h39-repeat
cmp /tmp/stdout39 /tmp/stdout39-repeat
;;
40)
cat >/tmp/bad40.mtx <<'EOF'
%%MatrixMarket matrix array real general
1 1
nan
EOF
cat >/tmp/rhs40.mtx <<'EOF'
%%MatrixMarket matrix array real general
1 1
1
EOF
cat >/tmp/m40.mtx <<'EOF'
%%MatrixMarket matrix coordinate real general
1 1 1
1 1 1
EOF
make -C "$APP" -s numsim
if "$APP/numsim" sparse-solve --input /tmp/m40.mtx --rhs /tmp/bad40.mtx --solver cg --precond none --tol 1e-8 --maxiter 2 >/tmp/o40 2>/tmp/e40; then exit 1; fi
;;
41)
cat >/tmp/src41.mtx <<'EOF'
%%MatrixMarket matrix array real general
9 1
0
0
0
0
1
0
0
0
0
EOF
cat >/tmp/left-41.mtx <<'EOF'
%%MatrixMarket matrix array real general
3 1
0
0
0
EOF
cat >/tmp/right-41.mtx <<'EOF'
%%MatrixMarket matrix array real general
3 1
0
0
0
EOF
cat >/tmp/bottom-41.mtx <<'EOF'
%%MatrixMarket matrix array real general
3 1
0
0
0
EOF
cat >/tmp/top-41.mtx <<'EOF'
%%MatrixMarket matrix array real general
3 1
0
0
0
EOF
make -C "$APP" -s numsim
rm -f /tmp/out41.mtx /tmp/h41
"$APP/numsim" poisson --nx 3 --ny 3 --x0 0 --x1 1 --y0 0 --y1 1 --source /tmp/src41.mtx --bc-left dirichlet:/tmp/left-41.mtx --bc-right neumann:/tmp/right-41.mtx --bc-bottom neumann:/tmp/bottom-41.mtx --bc-top neumann:/tmp/top-41.mtx --solver jacobi --tol 1e-8 --maxiter 500 --output /tmp/out41.mtx --history /tmp/h41 >/tmp/stdout41
grep -q '^converged: yes$' /tmp/stdout41
test "$(wc -l < /tmp/h41)" -le 501
grep -q '^%%MatrixMarket matrix array real general$' /tmp/out41.mtx
compile_run '
int main(void) { double *x=NULL; size_t n=0; OK(mm_read_vector("/tmp/out41.mtx",&x,&n)==0&&n==9&&NEAR(x[4],.25,1e-7)); free(x); return 0; }'
;;
*) echo "unknown/unsupported round $ROUND" >&2; exit 2;;
esac
