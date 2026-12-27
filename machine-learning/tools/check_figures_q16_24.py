"""Reproduce synthetic CART/boosting plots and verify numerical diagrams.
Run python tools/check_figures_q16_24.py [--write]. Requires numpy and sklearn.
Only --write replaces two generated TikZ figures; no source-page images used.
"""
import argparse, math
from pathlib import Path
import numpy as np
from sklearn.tree import DecisionTreeRegressor
from sklearn.linear_model import LinearRegression
ROOT=Path(__file__).resolve().parents[1]
F=ROOT/'figures'
def coord(points):
    return ' '.join(f'({x:.5f},{y:.5f})' for x,y in points)
def steps(fun,cuts,lo=-2,hi=2):
    vals=[lo]+sorted({float(c) for c in cuts if lo<c<hi})+[hi]
    return [(v, float(fun((a+b)/2))) for a,b in zip(vals[:-1],vals[1:]) for v in (a,b)]
def cuts(tree):
    return tree.tree_.threshold[tree.tree_.feature>=0]
def predict(m,x):
    return float(m.predict(np.array([[x]]))[0])
def generate_bias_variance():
    rng=np.random.RandomState(12);x=np.linspace(-2,2,21);f=lambda t:t*t-1
    ys=[f(x)+rng.normal(0,.40,len(x)) for _ in range(5)]
    out=[r'% Original synthetic numerical reconstruction; lecture 7-8 PDF pp.15-16: several learned predictors, mean and ideal.',
         r'\begin{tikzpicture}[x=1.22cm,y=.61cm,mlfig]'];stats=[]
    for depth,xshift in [(0,'0cm'),(4,'7cm')]:
        models=[(DecisionTreeRegressor(max_depth=depth,random_state=0) if depth else LinearRegression()).fit(x[:,None],y) for y in ys]
        curve=lambda fn,c: steps(fn,c) if depth else [(-2,fn(-2)),(2,fn(2))]
        boundaries=lambda m: cuts(m) if depth else []
        pred=lambda t:np.mean([predict(m,t) for m in models]);xx=np.linspace(-2,2,101)
        stats.append((np.mean((np.array([pred(t) for t in xx])-f(xx))**2),np.mean([np.var([predict(m,t) for m in models]) for t in xx])))
        out += [rf'\begin{{scope}}[xshift={xshift}]',
                r'\draw[axis](-2,-1.7)--(2.15,-1.7)node[right]{$x$};',
                r'\draw[axis](-2,-1.7)--(-2,3.8)node[above]{$y$};',
                r'\foreach \x in {-2,0,2}{\node[below] at (\x,-1.7){$\x$};}',
                r'\foreach \y in {-1,1,3}{\draw[black!14](-2,\y)--(2,\y);\node[left] at (-2,\y){$\y$};}',
                r'\node[above] at (0,3.8){'+(f'Дерево глубины {depth}' if depth else 'Линейная регрессия')+'};']
        for m in models:
            out += [r'\draw[mlblue!35,line width=.45pt] plot coordinates {'+coord(curve(lambda t:predict(m,t),boundaries(m)))+'};']
        out += [r'\draw[trend,mlblue,very thick,dashed] plot coordinates {'+coord(curve(pred,[v for m in models for v in boundaries(m)]))+'};',
                r'\draw[trend,black!85,domain=-2:2,samples=60] plot (\x,{\x*\x-1});',r'\end{scope}']
    out += [r'\begin{scope}[yshift=-.65cm]',
            r'\draw[mlblue!35,line width=.65pt](-2,-1.7)--(-1.5,-1.7)node[right,black]{Отдельные модели};',
            r'\draw[trend,mlblue,dashed](.93,-1.7)--(1.43,-1.7)node[right]{Средний прогноз};',
            r'\draw[trend,black!85](3.75,-1.7)--(4.25,-1.7)node[right]{Истинное среднее $m(x)$};',
            r'\end{scope}',r'\end{tikzpicture}']
    assert stats[0][0]>stats[1][0] and stats[0][1]<stats[1][1],stats
    return '\n'.join(out)+'\n',stats
def generate_boosting():
    rng=np.random.RandomState(0);x=np.linspace(-2,2,41); xv=(x[1:]+x[:-1])/2
    true=lambda t:t*t-1
    y=true(x)+rng.normal(0,.35,len(x));yv=true(xv); base=float(y.mean()); eta=.15
    p=np.repeat(base,len(x));pv=np.repeat(base,len(xv)); models=[]; mse=[]
    for t in range(1,81):
        m=DecisionTreeRegressor(max_depth=3,random_state=0).fit(x[:,None],y-p)
        models.append(m);p+=eta*m.predict(x[:,None]);pv+=eta*m.predict(xv[:,None])
        mse.append((t,float(np.mean((y-p)**2)),float(np.mean((yv-pv)**2))))
    best=min(mse,key=lambda z:z[2])
    assert best[0]==16 and 0.065<best[2]<0.068,best
    assert mse[-1][1]<best[1] and mse[-1][2]>best[2]
    pred=lambda z,n:base+eta*sum(predict(m,z) for m in models[:n])
    z=lambda v:math.log10(v)+3.3
    lines=[r'% Own synthetic experiment; lecture 7-8 PDF p.41 and p.46. No source pixels.',
           r'\begin{tikzpicture}[mlfig]',r'\begin{scope}[x=1.2cm,y=.60cm]',
           r'\draw[axis](-2,-1.7)--(2.15,-1.7)node[right]{$x$};',
           r'\draw[axis](-2,-1.7)--(-2,3.9)node[above]{$y$};',
           r'\node[above] at (0,3.9){Прогноз композиции};',
           r'\foreach \x in {-2,0,2}{\node[below] at (\x,-1.7){$\x$};}',
           r'\foreach \y in {-1,1,3}{\draw[black!14](-2,\y)--(2,\y);\node[left] at (-2,\y){$\y$};}',
           r'\draw[guide,domain=-2:2,samples=60]plot(\x,{\x*\x-1});']
    for n,opt in [(1,'mlorange,dashed,line width=.75pt'),(10,'trend,mlblue')]:
        lines += [r'\draw['+opt+'] plot coordinates {'+coord(steps(lambda t:pred(t,n),[v for m in models[:n] for v in cuts(m)]))+'};']
    lines += [r'\foreach \x/\y in {'+','.join(f'{a:.4f}/{b:.4f}' for a,b in zip(x,y))+'}{\\fill[black!35](\\x,\\y)circle(.70pt);}',
              r'\draw[mlorange,dashed](-2,-2.5)--(-1.60,-2.5)node[right]{1 дерево};',
              r'\draw[trend,mlblue](.10,-2.5)--(.50,-2.5)node[right]{10 деревьев};',
              r'\draw[guide](-2,-3.15)--(-1.60,-3.15)node[right]{$m(x)$, истина};',
              r'\fill[black!35](1.15,-3.15)circle(.9pt)node[right]{train};',r'\end{scope}',
              r'\begin{scope}[xshift=4.05cm,yshift=-1.02cm,x=.067cm,y=1.0cm]',
              r'\draw[axis](0,0)--(84,0)node[right]{$N$};',
              r'\draw[axis](0,0)--(0,3.6)node[above]{MSE};',
              r'\node[above] at (42,3.6){Ошибка и число деревьев};',
              r'\foreach \x in {20,40,60,80}{\node[below]at(\x,0){$\x$};}']
    for value,label in [(1,'1'),(.1,'0,1'),(.01,'0,01'),(.001,'0,001')]:
        lines += [rf'\draw[black!18](0,{z(value):.5f})--(80,{z(value):.5f});\node[left]at(0,{z(value):.5f}){{{label}}};']
    for j,opt in [(1,'trend,mlorange,dashed'),(2,'trend,mlblue')]:
        lines += [r'\draw['+opt+'] plot coordinates {'+coord((v[0],z(v[j])) for v in mse)+'};']
    yy=z(best[2]); lines += [rf'\draw[guide]({best[0]},0)--({best[0]},{yy:.5f});\fill[mlblue]({best[0]},{yy:.5f})circle(1.7pt);',
               rf'\node[above right,align=left,fill=white,inner sep=1pt]at({best[0]},{yy:.5f}){{минимум при $N={best[0]}$}};',
               r'\draw[trend,mlorange,dashed](0,-.52)--(8,-.52)node[right]{Обучение};',
               r'\draw[trend,mlblue](39,-.52)--(47,-.52)node[right]{Валидация};',
               r'\end{scope}',r'\end{tikzpicture}']
    return '\n'.join(lines)+'\n',best
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--write',action='store_true');args=parser.parse_args()
    a,stats=generate_bias_variance(); b,best=generate_boosting()
    for name,value in [('q16_predictions',a),('q19_validation',b)]:
        path=F/(name+'.tex')
        if args.write:path.write_text(value)
        else: assert path.read_text()==value,name+' generated TeX differs'
    assert 9/(1+2)+2+1==6
    assert 9*(1/3+2/3/4)==4.5 and 9/4==2.25
    assert (2+6)/2==4 and ((2-3)**2+(6-5)**2)/2==1
    assert 2*3*5==30 and 30+8+4-2==40
    assert [(sum([1,0,1][:i])+.5)/(i+1) for i in range(3)]==[.5,.75,.5]
    print('q16 empirical (bias²,variance):',stats)
    print('q19 synthetic validation minimum:',best)
    print('q16–24 visual numerical/reproducibility checks passed')
if __name__=='__main__':main()
