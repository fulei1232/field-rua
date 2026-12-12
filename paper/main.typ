#let forest=rgb("#165b3b")
#let ink=rgb("#161c19")
#let dim=rgb("#53645b")
#let sans="DejaVu Sans"
#let site="https://fulei1232.github.io/field-rua/"
#let repo="https://github.com/fulei1232/field-rua"
#let title=[FieldRUA: When the Camera Moves]
#set document(title:"FieldRUA: When the Camera Moves",keywords:("Robot-use agents","RGB-D","bimanual manipulation","MuJoCo","robot calibration"))
#set page(paper:"us-letter",margin:(x:17mm,top:19mm,bottom:18mm),columns:2,numbering:"1",
  header:context if counter(page).get().first()>1 [
  #set text(size:8.4pt,fill:dim)
  FieldRUA: When the Camera Moves #h(1fr) Research preprint · December 2026
  #v(-6pt)
  #line(length:100%,stroke:.4pt+rgb("#b1bfb5"))
  ])
#set columns(gutter:6.6mm)
#set text(font:"Libertinus Serif",size:9.8pt,lang:"en",fill:ink)
#set par(leading:.47em,justify:true,spacing:.60em)
#set heading(numbering:"1.1")
#show heading.where(level:1): set text(size:12.4pt)
#show heading.where(level:2): set text(size:10.3pt)
#show heading.where(level:1):set block(above:13pt,below:8pt)
#show heading.where(level:2):set block(above:10pt,below:6pt)
#show link:set text(fill:forest)
#show cite:set text(fill:rgb("#235e8a"))
#show figure.caption: set text(size:8.6pt)
#show figure.caption: set par(leading:.44em,justify:true)
#show figure.caption: it => align(left,it)
#set figure(gap:5pt)
#let art(file,desc,w:100%)=figure(placement:top,scope:"parent",image("figures/"+file+".pdf",width:w),caption:desc)
#let tab(body,desc)=figure(placement:top,scope:"parent",body,kind:table,supplement:[Table],caption:desc)
#place(top+center,scope:"parent",float:true,clearance:12pt)[
  #align(center)[
    #text(20pt,weight:"bold",title)
    #v(2pt)
    #text(14pt)[Live robot-use agents and the programs they leave behind]
    #v(4pt)
    #text(9pt,fill:dim)[Simulation study #h(10pt) · #h(10pt) 12 December 2026 #h(10pt) · #h(10pt) #link(site)[Project and videos] #h(10pt) · #h(10pt) #link(repo)[Code and data]]
  ]
  #v(6pt)
  #figure(image("figures/teaser.pdf",width:98%),caption:[*Live robot use across two simulation suites.* Twelve of the 39 initial task instructions. Each panel shows a recorded simulation state from a separate viewing camera. The operator received RGB-D views and robot state. The trials include joint lifting, airborne handover, insertion and contact with articulated fixtures. The project page includes the unsuccessful trials.])
]
#align(center)[*Abstract*]
A robot-use agent can identify a target correctly and still miss it when a camera moves. We study which failures persist when the agent's code runs without further model calls. GPT-6.3 Astra operated simulated Panda arms in 57 live episodes across 39 instructions. We froze nine task programs and ran six conditions on 900 matched task–reset pairs. Moving the camera rig while retaining its original calibration reduced sustained success from 93.1% to 7.0%. Aligning RGB-D observations to four reference triplets restored success to 91.2%, compared with 91.1% under exact calibration. Surface refinement reduced median workspace error from 1.65 to 0.11 mm, yet gained only five successes over sparse registration. The effect reversed between door opening and round-nut assembly. In nine additional scenes with stale calibration, warned live operators passed all nine tasks and the stored programs passed none. This small comparison illustrates why program reuse and live robot use require separate evaluation.

#include "chapters/01_Introduction.typ"
#art("alignment",[*One displacement, three cameras.* Top views at the reference reset and a new pot placement (a, b). Projections of elevated RGB-D points from all three views before and after registration (c, d). The position of the pot need not match between resets. The scale bars indicate 10 cm. The displaced example uses seed 1000.])
#include "chapters/02_Method.typ"
#art("handover",[*The handover began on the table.* The strips mark simulator grasp predicates for the giver and receiver. Both were true for 15 ticks (shaded). The curve follows the benchmark’s angle-adjusted hammer height relative to the table. The receiver had sole grasp during the final hold. These measurements were available only for analysis.],w:92%)
#include "chapters/03_Evaluation.typ"
#tab(include "tables/core.typ",[*Sustained success in the core experiment (%).* Each entry has 100 resets. Tape and clean use the original views. The other four conditions start with the same displaced views. Refined is the two-stage estimate. Oracle supplies the known camera pose.])
#art("performance",[*Task success and spatial accuracy.* Bars show sustained success over the fixed panel. Whiskers give 95% seed-block bootstrap intervals. Cumulative distributions show root mean square error (RMSE) over 18 workspace points for each task and reset. The horizontal error axis is logarithmic.],w:91%)
#include "chapters/04_Results.typ"
#art("switches",[*Which outcomes changed?* Each cell compares two runs for one reset and one task. Green indicates success only after refinement, red indicates success only in the comparison condition. The baseline in (a) retains stale calibration. In (b), the sparse estimate corrects the rig without surface refinement.])
#include "chapters/05_Discussion.typ"
= Conclusion
On this panel of agent-written programs, correcting the camera map recovered most of the performance lost after a remount. Finer geometric alignment helped a program that searched narrow height bands and hurt another that pulled a door handle. The contrast between live operation and reusing stored code makes the unit of evaluation consequential. To judge a robot-use system, readers need to know when the agent could still observe a mistake and change its approach.

#block[
  *Availability.* #link(repo)[Source code and records] and #link(site)[rollouts and tables] accompany this preprint. The supplement describes the reset checks, program interfaces, calibration interventions and limitations of replay.
]
#show bibliography: set text(size:8pt)
#show bibliography: set par(leading:.42em,justify:false)
#bibliography("refs.bib",style:"ieee",title:"References")
#pagebreak()
#set page(columns:1)
#set text(size:10.6pt)
#set par(leading:.55em,spacing:.70em)
#set heading(numbering:none)
#include "supplement.typ"
