#text(size:8.6pt)[#table(columns: (1.9fr,.75fr,.75fr,.75fr,.85fr,.9fr,1.6fr), align:(left,right,right,right,right,right,right,), stroke:none,inset:(x:3pt,y:4pt),fill:(x,y)=>if y==0 {rgb("#e8f2ea")} else if calc.even(y) {rgb("#f6f8f6")} else {white},table.hline(stroke:.65pt),
table.header([*Contrast*],[*Gain*],[*Loss*],[*Both*],[*Neither*],[*Δ (pp)*],[*95% interval*]),
[Refined − stale],[764],[6],[57],[73],[+84.22],[81.44 to 86.89],
[Sparse − stale],[758],[5],[58],[79],[+83.67],[80.78 to 86.33],
[Refined − sparse],[26],[21],[795],[58],[+0.56],[-0.89 to 2.00],
[Refined − oracle],[1],[0],[820],[79],[+0.11],[0.00 to 0.33],
[Oracle − clean],[4],[22],[816],[58],[-2.00],[-3.11 to -1.00],
[Clean − tape],[752],[2],[86],[60],[+83.33],[81.22 to 85.22],
table.hline(stroke:.65pt))]