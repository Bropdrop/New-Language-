#!/usr/bin/env python3
"""Optional report builder. Dependencies: reportlab, matplotlib."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / 'results'
FIGURES = ROOT / 'figures'
FIGURES.mkdir(exist_ok=True)
S = json.loads((RESULTS / 'summary.json').read_text())
C = json.loads((RESULTS / 'certificates.json').read_text())
V = json.loads((RESULTS / 'verification.json').read_text())
T = json.loads((RESULTS / 'triggered_repair.json').read_text())
if V['status'] != 'PASS':
    raise RuntimeError('Refusing to build a report without passing verification')

NAVY = '#152B3B'
TEAL = '#127E82'
AMBER = '#BD6E28'
MUTED = '#516574'
LIGHT = '#F0F5F7'


def draw_witness():
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11})
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 3.6))
    for ax, record, accent, label in zip(axes, C['witness']['states'], (TEAL, AMBER), ('World A', 'World B')):
        cells = [[int(c) for c in row] for row in record['trajectory']]
        ax.imshow(cells, cmap=ListedColormap(['#EEF2F4', accent]), vmin=0, vmax=1, aspect='equal')
        ax.set_xticks(range(12), [str(i) for i in range(12)], fontsize=8)
        ax.set_yticks(range(4), ['Now', 'Tick 1', 'Tick 2', 'Tick 3'], fontsize=10)
        ax.set_xticks([i - .5 for i in range(13)], minor=True)
        ax.set_yticks([i - .5 for i in range(5)], minor=True)
        ax.grid(which='minor', color='white', linewidth=2)
        ax.tick_params(which='both', length=0)
        ax.set_title(label + '  |  ' + record['initial'], loc='left', color=NAVY, fontsize=12, pad=16)
        for row, population in enumerate(record['populations']):
            ax.text(12.0, row, str(population), ha='left', va='center',
                    fontsize=14 if row == 3 else 11, weight='bold' if row == 3 else 'normal',
                    color=accent if row == 3 else MUTED)
        ax.text(12.0, -.85, 'Ones', fontsize=9, ha='left', color=MUTED)
        ax.add_patch(Rectangle((-.5, 2.5), 12, 1, fill=False, edgecolor=accent, linewidth=2))
        ax.set_xlim(-.5, 13.5)
        ax.set_ylim(3.7, -.5)
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.suptitle('Identical initial pair statistics. Different populations at tick three.',
                 x=.04, ha='left', y=.98, fontsize=14, weight='bold', color=NAVY)
    fig.text(.04, .025, 'Filled cell = 1. Each row is a simultaneous XOR update. The left and right edges wrap into a ring.',
             fontsize=9, color=MUTED)
    fig.subplots_adjust(left=.06, right=.99, top=.76, bottom=.15, wspace=.23)
    fig.savefig(FIGURES / 'verified_collision.png', dpi=200, facecolor='white')
    plt.close(fig)


draw_witness()
font_dir = Path('/usr/share/fonts/truetype/dejavu')
if not font_dir.exists():
    import matplotlib.font_manager as fm
    regular = fm.findfont('DejaVu Sans')
    bold = fm.findfont(fm.FontProperties(family='DejaVu Sans', weight='bold'))
else:
    regular = str(font_dir / 'DejaVuSans.ttf')
    bold = str(font_dir / 'DejaVuSans-Bold.ttf')
pdfmetrics.registerFont(TTFont('DV', regular))
pdfmetrics.registerFont(TTFont('DV-Bold', bold))
pdfmetrics.registerFontFamily('DV', normal='DV', bold='DV-Bold', italic='DV', boldItalic='DV-Bold')
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodyDV', fontName='DV', fontSize=10, leading=14.5,
                          textColor=colors.HexColor(NAVY), spaceAfter=9))
styles.add(ParagraphStyle(name='SmallDV', parent=styles['BodyDV'], fontSize=8.4, leading=12, spaceAfter=7,
                          textColor=colors.HexColor(MUTED)))
styles.add(ParagraphStyle(name='TitleDV', fontName='DV-Bold', fontSize=29, leading=34,
                          textColor=colors.HexColor(NAVY), spaceAfter=16))
styles.add(ParagraphStyle(name='HeadingDV', fontName='DV-Bold', fontSize=19, leading=24,
                          textColor=colors.HexColor(NAVY), spaceAfter=13))
styles.add(ParagraphStyle(name='SubDV', fontName='DV-Bold', fontSize=11.5, leading=16,
                          textColor=colors.HexColor(TEAL), spaceBefore=8, spaceAfter=7))
styles.add(ParagraphStyle(name='KickerDV', fontName='DV-Bold', fontSize=9, leading=13,
                          textColor=colors.HexColor(TEAL), spaceAfter=14))
styles.add(ParagraphStyle(name='CellDV', parent=styles['BodyDV'], fontSize=9, leading=12, spaceAfter=0))
styles.add(ParagraphStyle(name='FormulaDV', fontName='DV', fontSize=11, leading=16,
                          alignment=TA_CENTER, textColor=colors.HexColor(NAVY),
                          backColor=colors.HexColor(LIGHT), borderPadding=9, spaceBefore=4, spaceAfter=13))

story = []


def p(text, style='BodyDV'):
    return Paragraph(text, styles[style])


def add(text, style='BodyDV'):
    story.append(p(text, style))


def heading(title):
    add(title, 'HeadingDV')


def sub(title):
    add(title, 'SubDV')


def table(rows, widths, header=True):
    data = [[p(str(cell), 'CellDV') for cell in row] for row in rows]
    item = Table(data, colWidths=widths, hAlign='LEFT', repeatRows=1 if header else 0)
    command = [('VALIGN', (0, 0), (-1, -1), 'TOP'),
               ('LEFTPADDING', (0, 0), (-1, -1), 9), ('RIGHTPADDING', (0, 0), (-1, -1), 9),
               ('TOPPADDING', (0, 0), (-1, -1), 7), ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
               ('LINEBELOW', (0, 0), (-1, 0), .8, colors.HexColor(TEAL))]
    if header:
        command += [('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E1EDF0'))]
    for index in range(1 if header else 0, len(rows)):
        if index % 2:
            command.append(('BACKGROUND', (0, index), (-1, index), colors.HexColor('#F4F7F8')))
    item.setStyle(TableStyle(command))
    story.extend([item, Spacer(1, 11)])


def next_page():
    story.append(PageBreak())


add('RESEARCH PILOT / DISTINCTION-001 / 02 DECEMBER 2026', 'KickerDV')
add('When a description<br/>loses the future', 'TitleDV')
add('An exact experiment in discovering missing distinctions', 'SubDV')
add('<b>Finding:</b> two small worlds can agree on every aggregated pair statistic and still have different futures. A four-cell observable repairs the prediction. The first comparison of counterexample memory against restarting checks is effectively a tie.')
table([
    ['<b>131,070</b><br/>states in the exact census', '<b>863,744</b><br/>transfer predictions replayed', '<b>0</b><br/>transfer mismatches'],
], [172, 172, 172], header=False)
story.append(Image(str(FIGURES / 'verified_collision.png'), width=516, height=154.8))
story.append(Spacer(1, 11))
add('The two worlds begin with four ones and identical counts of 00, 01, 10 and 11 at every cyclic separation. Their population trajectories are <b>4, 6, 6, 4</b> and <b>4, 6, 6, 8</b>. A model restricted to those initial summaries cannot predict both correctly.')
add('<b>Scope.</b> This is a deterministic program-synthesis pilot with an author-supplied feature grammar. It does not establish open-ended AI creativity or an advantage over a language model. One assistant conducted the work; no other agents or paid model calls were used.', 'SmallDV')
add('Version 0.1.0. Complete source, raw trials, certificate replay and written proofs accompany this note. The evidence has been checked by a separate implementation; no proof-assistant compilation is claimed.', 'SmallDV')

next_page()
heading('1. A certificate that a language is insufficient')
add('Let a world be a ring of n binary cells. All cells update simultaneously: a cell becomes 1 exactly when it differs from its clockwise neighbour. Positions are interpreted modulo n.')
add('F(x)<sub>i</sub> = x<sub>i</sub> XOR x<sub>i+1</sub>', 'FormulaDV')
add('Let W(x) count ones, and let D<sub>d</sub>(x) count mismatches between cells separated by d positions. The old representation is the population together with every distinct pair distance:')
add('Phi(x) = (W(x), D<sub>1</sub>(x), ..., D<sub>floor(n/2)</sub>(x)).', 'FormulaDV')
add('This contains the full <i>aggregated</i> pair tables. At distance d, counts of 01 and 10 both equal D<sub>d</sub>/2; count(11) = W - D<sub>d</sub>/2; count(00) = n - W - D<sub>d</sub>/2. It does not preserve the labelled value of each individual pair.')
table([
    ['Measurement', 'World A', 'World B'],
    ['Initial string', '110010100000', '110100010000'],
    ['Population W', '4', '4'],
    ['Mismatch counts D1 through D6', '6, 6, 6, 6, 6, 4', '6, 6, 6, 6, 6, 4'],
    ['Population after three ticks', '<b>4</b>', '<b>8</b>'],
], [210, 153, 153])
sub('The obstruction proof')
add('If Phi(a) = Phi(b), every deterministic function of Phi must produce the same answer for a and b. Since the true future populations differ, no such predictor can be correct on both. This excludes an entire family of downstream models, regardless of their size or training.')
add('Under an equal mixture of just these two states, even a randomized predictor using only Phi has expected exact-match accuracy at most 50%. Extra measurements or an observed trajectory can provide information outside that restriction.')
add('Attribution: the supports {0,1,4,6} and {0,1,3,7} form a known homometric pair, explicitly recorded by Jedrzejewski and Johnson [4]. The search recovered that pair; no historical priority for it is claimed.', 'SmallDV')

next_page()
heading('2. Exact ceilings and a compact repair')
add('The census partitions every state by its feature vector. Within each class, an optimal predictor chooses the most frequent target value. Summing those class maxima gives an exact accuracy ceiling for <i>any</i> function of the old representation under uniform initial states.')
rows = [['Ring size', 'Best possible correct', 'Unavoidable errors', 'Accuracy ceiling']]
for record in C['census']:
    if record['n'] >= 12:
        rows.append([record['n'], f"{record['optimal_correct']:,} / {record['states']:,}",
                     f"{record['unavoidable_errors']:,}", f"{100*record['optimal_accuracy']:.4f}%"])
table(rows, [75, 165, 135, 141])
add('Every state for ring sizes 1 through 11 was also checked, with no collision for this particular target and representation. Size 12 is therefore the first failure. These are exact combinatorial ceilings, not scores measured from a trained classifier.', 'SmallDV')
sub('The recovered feature')
add('Define P<sub>A</sub>(x) as the number of positions where the XOR of cells at offsets A is 1. The collision-triggered search used the two witness states as its initial evidence. It rejected 29 earlier candidates and selected A = {0,1,2,3}.')
add('W(F<sup>3</sup>x) = P<sub>{0,1,2,3}</sub>(x).', 'FormulaDV')
table([
    ['Horizon', 'Recovered offset set A'],
    ['1 / 2 / 4', '{0,1} / {0,2} / {0,4}'],
    ['3', '{0,1,2,3}'],
    ['5 / 6', '{0,1,4,5} / {0,2,4,6}'],
    ['7', '{0,1,2,3,4,5,6,7}'],
], [100, 416])
add('The seven selected expressions were tested on unseen ring sizes: <b>860,160</b> predictions exhaust all states of sizes 13-16; <b>3,584</b> additional predictions use sampled states of sizes 17, 31, 64 and 127. There were no mismatches. All 863,744 were replayed independently.')
add('The available syntax already contained these expressions. Selection within that language is a synthesis result; it is not evidence that an LLM invented new operators.', 'SmallDV')

next_page()
heading('3. Proofs beyond the finite examples')
sub('Why the repair holds on every ring')
add('Over the field with two elements, the update is F = I + S, where S is the cyclic shift. The commuting-operator binomial identity gives F<sup>h</sup> = sum<sub>j</sub> (binomial(h,j) mod 2) S<sup>j</sup>. Therefore the future population equals P<sub>A</sub>, with A containing exactly the positions of odd binomial coefficients.')
add('For h = 3, all four coefficients are odd, giving the repaired feature directly. The identity is valid on every ring; offsets that coincide modulo n cancel in pairs. The independent checker validates the recovered supports using binomial coefficients, separately from the search implementation.')
sub('An infinite family of indistinguishable summaries')
add('Repeat each 12-cell witness m times. Its population and every pair count are multiplied by m, with pair distances reduced modulo 12. The update commutes with repetition. The two repeated worlds still have identical complete pair statistics, but their populations at tick three are 4m and 8m. This proves failure on every size n = 12m.')
add('Preservation of homometry under repetition is an established property [4, Theorem 3]. Here the local update also preserves the repeated structure, giving the stated dynamical obstruction.')
sub('The obstruction also reaches arbitrarily long horizons')
add('Replace each cell by a block of q identical cells, where q = 2<sup>k</sup>. Call this operation B<sub>q</sub>. For a displacement d = uq + r with 0 &lt;= r &lt; q, count starting positions inside each block:')
add('D<sub>d</sub>(B<sub>q</sub>x) = (q-r) D<sub>u</sub>(x) + r D<sub>u+1</sub>(x).', 'FormulaDV')
add('Thus equal pair spectra remain equal. Repeated squaring gives F<sup>q</sup> = I + S<sup>q</sup>. A q-cell shift moves one whole block, so F<sup>q</sup>B<sub>q</sub> = B<sub>q</sub>F. Applying this three times gives F<sup>3q</sup>B<sub>q</sub> = B<sub>q</sub>F<sup>3</sup>.')
add('<b>General consequence.</b> For every m &gt;= 1 and q = 2<sup>k</sup>, there is a pair on n = 12mq cells with identical complete pair statistics and different populations at horizon 3q: <b>4mq versus 8mq</b>.')
add('Twenty finite lifts were checked as implementation checks. The unbounded claim follows from the displayed algebra and counting argument, not from extrapolation. These are written proofs using elementary identities; historical novelty has not been established.', 'SmallDV')

next_page()
heading('4. The efficiency hypothesis did not win')
add('Both search variants received the same 128 parity templates, ordered by arity and span with seeded tie breaking. Both saw the same seeded state order and cached oracle labels. The ledger variant checked saved counterexamples before scanning a new candidate; the restart variant began the scan again.')
table([
    ['Quantity', 'Ledger', 'Restart'],
    ['Runs', '140', '140'],
    ['Certified horizon/seed tasks', '140 / 140', '140 / 140'],
    ['Oracle state queries per successful run', '4,096', '4,096'],
    ['Aggregate cell-work proxy', f"{S['aggregate_ledger_work']:,}", f"{S['aggregate_restart_work']:,}"],
    ['Median work ratio for every horizon', '1.000000', 'Reference'],
], [260, 128, 128])
add('Across 140 matched task/seed pairs, the aggregate work ratio was <b>0.999914</b>: about <b>0.008589%</b> less counted work for the ledger. This is effectively a tie. The evidence does not support a meaningful efficiency advantage in this pilot.')
add('The proxy counts oracle cell updates plus feature cell reads, including final exhaustive certification. It excludes Python control overhead and memory costs. Wall times are recorded but are not treated as a reliable machine-independent speed benchmark.', 'SmallDV')
sub('A control that must fail')
add('The same finite single-parity grammar was asked to predict one-step population for the nonlinear rule x<sub>i-1</sub> XOR (x<sub>i</sub> OR x<sub>i+1</sub>). It returned <b>grammar_exhausted</b>. All 128 candidates have an independently replayed counterexample. This rejects that supplied grammar for the control; it does not reject richer languages.')
sub('Independent checks')
add('A separate implementation represents states as cell lists and computes features by direct sums. It imports none of the generator, synthesis or world modules. It replayed the 131,070-state census, all 863,744 transfer predictions, 239 canonical candidate refutations, 29 collision-triggered refutations, 128 nonlinear refutations and 20 lifted certificates.')
add('Five deliberately altered evidence records were rejected: a changed future count, an omitted distance, a flipped initial cell, an incorrect repair and a false claim of perfect pairwise accuracy. These are integrity checks on the experiment, not a general security assessment.', 'SmallDV')

next_page()
heading('5. What this changes in the research question')
add('The strongest finding is a distinction between two causes of failure: an inadequate answer within a useful representation, and a representation that has discarded the information needed for any correct answer. A verified collision diagnoses the second case directly.')
add('For the latter case, more computation on the same summary cannot recover the missing fact. The investigator must acquire a different observable. This pilot provides an exact benchmark where that necessity can be proved and the repair can be checked.')
sub('Limits that determine the next experiment')
add('The current engine enumerates an author-supplied grammar, uses a known exact world and receives chosen prediction horizons. The successful forms were already expressible. Larger-ring transfer is useful validation, but it is transfer within one algebraic family. No language-model comparison, weight training or subjective-curiosity claim follows.')
add('The next substantive test is a single model on hidden nonlinear worlds, with the ability to propose new operators. Compare certificate-driven exploration, unrestricted exploration and random experiments under matched total token, oracle and checking budgets. Hold out whole world families, charge interpreter changes and failed proposals, and verify the resulting rules independently. This study is specified in NEXT_EXPERIMENT.json and has not been run.')
sub('Prior work and attribution')
add('Counterexample-guided abstraction refinement [1], counterexample-guided synthesis [2] and compression-progress motivation [3] are existing research traditions. The witness pair and its homometric repetitions are also known [4]. The proposal should be assessed as a concrete combination and experimental agenda; neither its wording nor this pilot establishes historical novelty.')
add('The Nature paper in the motivating screenshot concerns closed-loop multi-model conversation. Here an executable checker supplies experimental feedback. This experiment is neither a replication nor a refutation of that study. The publisher listing was accessible; full-text retrieval was not.', 'SmallDV')
sub('Sources and reproduction')
add('[1] Clarke et al. (2003), <i>Counterexample-Guided Abstraction Refinement for Symbolic Model Checking</i>. Preliminary CAV 2000 version. <link href="https://www.cs.cmu.edu/~emc/papers/Papers%20In%20Refereed%20Journals/Counterexample-guided%20abstraction%20refinement.pdf" color="#127E82">CMU paper</link>.', 'SmallDV')
add('[2] Solar-Lezama (2008), <i>Program Synthesis By Sketching</i>, UCB/EECS-2008-176. <link href="https://www2.eecs.berkeley.edu/Pubs/TechRpts/2008/EECS-2008-176.html" color="#127E82">Berkeley report</link>.', 'SmallDV')
add('[3] Schmidhuber (2009), <i>Driven by Compression Progress</i>, arXiv:0812.4360v2. <link href="https://people.idsia.ch/~juergen/driven2009.pdf" color="#127E82">Author manuscript</link>.', 'SmallDV')
add('[4] Jedrzejewski and Johnson (2013), <i>The Structure of Z-Related Sets</i>, arXiv:1304.6608, Example 2 and Theorem 3. <link href="https://arxiv.org/pdf/1304.6608" color="#127E82">Research paper</link>.', 'SmallDV')
add('Reproduce from the accompanying directory: <b>python run_experiment.py</b>, then <b>python verify.py</b>. Python standard library only. THEORY.txt contains the full written derivation; results/ contains raw data and evidence.', 'SmallDV')


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor('#D9E3E8'))
    canvas.line(48, 34, 564, 34)
    canvas.setFont('DV', 8)
    canvas.setFillColor(colors.HexColor(MUTED))
    canvas.drawString(48, 22, 'DISTINCTION-001 | Research pilot v0.1.0 | 2 December 2026')
    canvas.drawRightString(564, 22, str(doc.page))
    canvas.restoreState()


path = ROOT / 'Missing_Distinction_Research_Note.pdf'
doc = SimpleDocTemplate(str(path), pagesize=letter, rightMargin=48, leftMargin=48,
                        topMargin=44, bottomMargin=48,
                        title='When a description loses the future - DISTINCTION-001',
                        author='Research developed in conversation with Stackbleed',
                        subject='Exact representation failures, synthesis pilot and reproducible evidence')
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(path)
