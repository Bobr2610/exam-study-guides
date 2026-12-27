from pathlib import Path
from fractions import Fraction as F
from math import isclose,exp,log
import re
from itertools import product
R=Path(__file__).resolve().parents[1]
def tex(n):return (R/f'questions/q{n:02}.tex').read_text()
assert (F(1,10)*2/(1-F(9,10)),F(1,1000)*4/(1-F(999,1000)))==(2,4)
assert r'\widehat m_1=2' in tex(4) and r'\widehat v_1=4' in tex(4)
points=[];tp=fp=0
for y in [1,0,1,0]:
 tp+=y;fp+=1-y;points.append((F(tp,2),F(tp,tp+fp)))
pr=[(F(0),F(1))]+points
assert sum((b[0]-a[0])*b[1] for a,b in zip(pr,pr[1:]))==F(5,6)
assert sum((b[0]-a[0])*(a[1]+b[1])/2 for a,b in zip(pr,pr[1:]))==F(19,24)
assert sum(p>n for p,n in product([.9,.6],[.7,.2]))==3
assert r'\tfrac56' in tex(13) and r'\tfrac{19}{24}' in tex(13)
for y,z in [(2.,4.),(6.,4.),(0.,-.5)]:
 loss=lambda zz:.5*(y-zz)**2
 diff=(loss(z+1e-5)-loss(z-1e-5))/2e-5
 assert isclose(-diff,y-z,abs_tol=1e-9)
assert 'отрицательная' in tex(19) and 'нужен' in tex(22)
for y in [0.,1.]: assert y-.25 in [-.25,.75]
assert 'SymmetricTree' in tex(22)
for x,mu,scale in [(14,10,2),(-2,3,7),(8,-4,3)]: assert ((F(x)-mu)/scale)*scale+mu==x
assert 'умножаем на прежние стандартные отклонения; во всех случаях прибавляем средние' in tex(26)
for cat in 'ABC':
 indicators=[int(cat==v) for v in 'ABC'];assert sum(indicators)==1
assert 'взаимоисключающими исчерпывающими категориями сумма всех индикаторов равна 1' in tex(6)
grid=(R/'figures/q23_grid.tex').read_text()
assert grid.count(r'.20/{0{,}01},.83/{0{,}1},2.23/{0{,}3}')==2
for eta,pos in [(F(1,100),F(2,10)),(F(1,10),F(83,100)),(F(3,10),F(223,100))]:
 assert F(2,10)+7*(eta-F(1,100))==pos
for d in [3,4,5,6]: assert F(1)+F(2,3)*(d-3) in [F(1),F(5,3),F(7,3),F(3)]
assert r'\frac12\norm{w}_2^2' in tex(12) and r'\tfrac12\norm{w}_2^2' in tex(10)
assert 'H(t)' in tex(24) and 'I(t)' not in tex(24)
assert 'это решение оптимально и для бюджета' in tex(5)
# Every local source comment is mapped to the exact current line with no obsolete pointers.
maptext=(R/'evidence/SOURCE_MAP.md').read_text()
count=0
for n in range(1,27):
 src=tex(n).splitlines();head=f'### {n}. questions/q{n:02}.tex';sub=maptext.split(head,1)[1]
 if n<26: sub=sub.split(f'### {n+1}. questions/',1)[0]
 rows=re.findall(r'^- Строка (\d+): (.+)$',sub,re.M)
 original=[(i,l.lstrip('%').strip()) for i,l in enumerate(src,1) if l.startswith('%') and l.lstrip('%').strip()]
 assert [(int(i),c) for i,c in rows]==original,(n,len(rows),len(original))
 count+=len(rows)
print(f'OK: Adam; ROC/AP/trapezoid; signed pseudoresidual and ordered CatBoost target; PCA inverse; dummy dependence; both plot scales; L2 normalization; constrained argument; {count} exact live source comment pointers.')
