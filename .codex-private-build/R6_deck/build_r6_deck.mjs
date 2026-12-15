import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const root = 'C:/Users/ettaz/OneDrive/Documents/ChatGPT/labiod';
const buildDir = path.join(root, '.codex-private-build', 'R6_deck');
const renderDir = path.join(buildDir, 'rendered');
const outputDir = path.join(root, 'output');
const finalPath = path.join(outputDir, 'presentation_projet_R6_2026-12-09.pptx');
const candidatePath = path.join(buildDir, 'candidate.pptx');
const receiptPath = path.join(buildDir, 'presentation_projet_R6_validation.json');
const paperPath = 'C:/Users/ettaz/OneDrive/Documents/Labidprojet/articles/articles/R6_Luo2024.pdf';
const projectPath = 'C:/Users/ettaz/OneDrive/Documents/Labidprojet/projet_R6';
const runtimeRoot = 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt/dependencies';
const artifactModule = path.join(runtimeRoot, 'node', 'node_modules', '@oai', 'artifact-tool', 'dist', 'artifact_tool.mjs');
const skillDir = 'C:/Users/ettaz/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.10127/skills/presentations';
const helperPath = path.join(skillDir, 'container_tools', 'artifact_tool_utils.mjs');
const { Presentation, PresentationFile } = await import(pathToFileURL(artifactModule).href);
const { finalizePresentation, resolvePresentationFont } = await import(pathToFileURL(helperPath).href);

const fontFamily = resolvePresentationFont();
const C = {
  ink: '#15243A', muted: '#52647A', bg: '#F5F8FC', paper: '#FFFFFF',
  line: '#D9E2EC', teal: '#0D9488', tealLight: '#D8F3EF', blue: '#3978C5',
  blueLight: '#E4EFFC', amber: '#D98B18', amberLight: '#FFF0D6',
  red: '#C65353', redLight: '#FBE6E6', dark: '#0B1628', dark2: '#12243A',
  white: '#FFFFFF', soft: '#E8EEF5', green: '#17805D', greenLight: '#E0F4E9',
};
const ppt = Presentation.create({ slideSize: { width: 1280, height: 720 } });

function addRect(slide, name, x, y, w, h, fill, opts = {}) {
  return slide.shapes.add({
    geometry: opts.geometry ?? 'roundRect', name,
    position: { left: x, top: y, width: w, height: h, ...(opts.rotation ? { rotation: opts.rotation } : {}) },
    fill,
    line: { style: 'solid', fill: opts.stroke ?? 'none', width: opts.stroke ? (opts.strokeWidth ?? 1) : 0 },
    ...((opts.geometry ?? 'roundRect') === 'roundRect' || (opts.geometry ?? 'roundRect') === 'rect' ? { borderRadius: opts.radius ?? 16 } : {}),
  });
}
function addText(slide, name, value, x, y, w, h, opts = {}) {
  const shape = slide.shapes.add({
    geometry: 'textbox', name,
    position: { left: x, top: y, width: w, height: h },
    fill: 'none', line: { style: 'solid', fill: 'none', width: 0 },
  });
  shape.text = value;
  shape.text.style = {
    typeface: fontFamily,
    fontSize: `${opts.size ?? 18}pt`,
    color: opts.color ?? C.ink,
    bold: opts.bold ?? false,
    alignment: opts.align ?? 'left',
    verticalAlignment: opts.valign ?? 'top',
    wrap: 'square',
    autoFit: 'shrinkText',
    insets: opts.insets ?? 0,
    ...(opts.italic ? { italic: true } : {}),
  };
  return shape;
}
function card(slide, x, y, w, h, opts = {}) {
  return addRect(slide, opts.name ?? 'card', x, y, w, h, opts.fill ?? C.paper, {
    stroke: opts.stroke ?? C.line, radius: opts.radius ?? 18,
  });
}
function pill(slide, label, x, y, w, fill, color, opts = {}) {
  addRect(slide, `pill-${label}`, x, y, w, opts.h ?? 30, fill, { radius: 15 });
  addText(slide, `pill-label-${label}`, label, x + 7, y + 3, w - 14, (opts.h ?? 30) - 6, {
    size: opts.size ?? 11, bold: true, color, align: 'center', valign: 'middle',
  });
}
function footer(slide, num, source, dark = false) {
  const color = dark ? '#A8B6C8' : '#718096';
  const line = dark ? '#263A52' : C.line;
  addRect(slide, `footer-line-${num}`, 64, 672, 1152, 1, line, { radius: 0 });
  addText(slide, `footer-source-${num}`, source, 68, 679, 1055, 23, { size: 9, color, valign: 'middle' });
  addText(slide, `footer-number-${num}`, String(num).padStart(2, '0'), 1150, 678, 62, 24, { size: 10, bold: true, color, align: 'right', valign: 'middle' });
}
function notes(slide, text) { slide.speakerNotes.text = text; }
function header(slide, num, section, title, subtitle, source, note) {
  slide.background.fill = C.bg;
  pill(slide, section.toUpperCase(), 66, 22, Math.min(290, 44 + section.length * 10), C.tealLight, C.teal, { size: 10, h: 24 });
  addText(slide, `title-${num}`, title, 66, 54, 1146, 48, { size: 29, bold: true, color: C.ink, valign: 'middle' });
  addText(slide, `subtitle-${num}`, subtitle.replace(/[.。]$/, ''), 68, 105, 1130, 40, { size: 16, color: C.muted, valign: 'middle' });
  addRect(slide, `header-rule-${num}`, 66, 151, 1148, 2, C.line, { radius: 0 });
  footer(slide, num, source);
  notes(slide, note);
}
function metricCard(slide, x, y, w, label, value, color, detail = '') {
  card(slide, x, y, w, 114, { fill: C.paper, stroke: C.line, radius: 16 });
  addText(slide, `${label}-label`, label, x + 18, y + 14, w - 36, 24, { size: 13, bold: true, color: C.muted });
  addText(slide, `${label}-value`, value, x + 18, y + 39, w - 36, 42, { size: 26, bold: true, color, valign: 'middle' });
  if (detail) addText(slide, `${label}-detail`, detail, x + 18, y + 84, w - 36, 20, { size: 11, color: C.muted, valign: 'middle' });
}
function comparisonPanel(slide, x, y, w, h, title, rmse, pcc, accent, subline = '') {
  card(slide, x, y, w, h, { fill: C.paper, stroke: C.line, radius: 18 });
  addRect(slide, `${title}-accent`, x, y, 8, h, accent, { radius: 3 });
  addText(slide, `${title}-heading`, title, x + 26, y + 20, w - 52, 36, { size: 20, bold: true, color: C.ink, valign: 'middle' });
  addText(slide, `${title}-rmse-label`, 'RMSE  ↓', x + 26, y + 76, 148, 25, { size: 13, bold: true, color: C.muted });
  addText(slide, `${title}-rmse`, rmse, x + 26, y + 103, 210, 45, { size: 30, bold: true, color: accent, valign: 'middle' });
  addText(slide, `${title}-pcc-label`, 'PCC moyen  ↑', x + 260, y + 76, 180, 25, { size: 13, bold: true, color: C.muted });
  addText(slide, `${title}-pcc`, pcc, x + 260, y + 103, w - 286, 45, { size: pcc.length > 12 ? 24 : 28, bold: true, color: accent, valign: 'middle' });
  if (subline) addText(slide, `${title}-subline`, subline, x + 26, y + h - 55, w - 52, 38, { size: 13, color: C.muted, valign: 'middle' });
}
function addSourceNote() {
  return `Article : ${paperPath}. Projet : ${projectPath}. Les résultats sont des moyennes simples des métriques calculées sujet par sujet (14 sujets réels); PCC désigne la corrélation de Pearson.`;
}

// 1 — Cover
{
  const s = ppt.slides.add(); s.background.fill = C.dark;
  pill(s, 'PROJET R6  •  EEG & PERCLOS', 72, 66, 260, '#183652', '#7CE0D2', { size: 11, h: 32 });
  addText(s, 'cover-title', 'Prédire la somnolence\nà partir de l’EEG', 72, 144, 640, 172, { size: 42, bold: true, color: C.white, valign: 'middle' });
  addText(s, 'cover-subtitle', 'De l’article de Luo et al. aux expériences réalisées dans notre projet', 76, 336, 570, 82, { size: 20, color: '#C0CDDC', valign: 'middle' });
  addText(s, 'cover-label', 'PROBLÉMATIQUE  ·  MÉTHODES  ·  RÉSULTATS', 78, 458, 540, 30, { size: 12, bold: true, color: '#7CE0D2', valign: 'middle' });
  addRect(s, 'cover-wave-panel', 730, 124, 478, 366, C.dark2, { radius: 24, stroke: '#29435E' });
  s.shapes.add({ geometry: 'custom', name: 'cover-eeg-wave', position: { left: 780, top: 190, width: 380, height: 165 }, fill: 'none', line: { style: 'solid', fill: '#3BD0BC', width: 4 }, customPaths: [{ width: 380, height: 165, commands: [{ moveTo: { x: 0, y: 88 } }, { lineTo: { x: 50, y: 88 } }, { lineTo: { x: 68, y: 72 } }, { lineTo: { x: 90, y: 110 } }, { lineTo: { x: 114, y: 24 } }, { lineTo: { x: 137, y: 144 } }, { lineTo: { x: 160, y: 75 } }, { lineTo: { x: 182, y: 88 } }, { lineTo: { x: 235, y: 88 } }, { lineTo: { x: 255, y: 68 } }, { lineTo: { x: 278, y: 118 } }, { lineTo: { x: 301, y: 34 } }, { lineTo: { x: 326, y: 137 } }, { lineTo: { x: 350, y: 88 } }, { lineTo: { x: 380, y: 88 } }] }] });
  addRect(s, 'cover-chip-1', 770, 392, 118, 52, '#1A3852', { radius: 14 });
  addText(s, 'cover-chip-1-text', 'EEG', 780, 400, 98, 36, { size: 16, bold: true, color: C.white, align: 'center', valign: 'middle' });
  addText(s, 'cover-arrow', '→', 894, 399, 38, 38, { size: 23, bold: true, color: '#7CE0D2', align: 'center', valign: 'middle' });
  addRect(s, 'cover-chip-2', 936, 392, 118, 52, '#1A3852', { radius: 14 });
  addText(s, 'cover-chip-2-text', '90 DE', 946, 400, 98, 36, { size: 16, bold: true, color: C.white, align: 'center', valign: 'middle' });
  addText(s, 'cover-arrow-2', '→', 1060, 399, 38, 38, { size: 23, bold: true, color: '#7CE0D2', align: 'center', valign: 'middle' });
  addRect(s, 'cover-chip-3', 1096, 392, 90, 52, '#1A3852', { radius: 14 });
  addText(s, 'cover-chip-3-text', 'PERCLOS', 1100, 400, 82, 36, { size: 10, bold: true, color: C.white, align: 'center', valign: 'middle' });
  addText(s, 'cover-date', 'Présentation du projet • 9 décembre 2026', 76, 632, 650, 28, { size: 12, color: '#9BAFC4', valign: 'middle' });
  footer(s, 1, 'Projet R6 • données SEED-VLA / SEED-VRW', true);
  notes(s, `Présentation fondée sur le dossier ${projectPath} et l’article fourni ${paperPath}.`);
}

// 2 — Executive summary
{
  const s = ppt.slides.add();
  header(s, 2, 'En bref', 'Ce que montrent nos expériences', 'Une adaptation simple aide un peu le Ridge ; les résultats restent très variables selon les personnes.', 'Sources : results/*.csv ; reports/Carte1.md', addSourceNote());
  const xs = [70, 456, 842];
  const titles = ['Ridge aligné', 'Calibration sans labels', 'Calibration avec labels'];
  const vals = [['0,175', 'RMSE moyen', '↓ vs 0,183'], ['0,183', 'RMSE moyen', 'PCC baisse : 0,209 → 0,184'], ['0,185', 'RMSE moyen', 'PCC monte : 0,209 → 0,228']];
  const pc = ['0,251 PCC', 'PCC 0,184', 'PCC 0,228'];
  for (let i=0;i<3;i++) {
    card(s, xs[i], 190, 350, 286, { fill: C.paper, stroke: C.line });
    pill(s, i===0?'SANS LABELS REAL':i===1?'20 % EEG':'20 % EEG + PERCLOS', xs[i]+20, 210, 185, i===2?C.amberLight:C.tealLight, i===2?C.amber:C.teal, { size: 9 });
    addText(s, `summary-title-${i}`, titles[i], xs[i]+22, 256, 305, 46, { size: 19, bold: true });
    addText(s, `summary-val-${i}`, vals[i][0], xs[i]+22, 311, 300, 58, { size: 35, bold: true, color: i===2?C.amber:C.teal, valign: 'middle' });
    addText(s, `summary-metric-${i}`, vals[i][1], xs[i]+24, 368, 280, 24, { size: 13, bold: true, color: C.muted });
    addText(s, `summary-detail-${i}`, `${pc[i]}\n${vals[i][2]}`, xs[i]+24, 406, 296, 50, { size: 14, color: C.ink, valign: 'middle' });
  }
  addRect(s, 'summary-takeaway', 70, 510, 1122, 102, C.dark, { radius: 18 });
  addText(s, 'summary-takeaway-text', 'Notre meilleur chiffre de PCC reste bien inférieur à celui publié pour CS2DA.\nLes protocoles ne sont toutefois pas identiques : on compare des repères, pas un duel contrôlé.', 94, 527, 1072, 68, { size: 18, bold: true, color: C.white, valign: 'middle' });
}

// 3 — Problem statement
{
  const s = ppt.slides.add();
  header(s, 3, 'Problématique', 'Le défi : passer du laboratoire à la conduite réelle', 'Un modèle entraîné sur certains sujets et certaines conditions peut-il suivre le PERCLOS ailleurs ?', 'Source : R6_Luo2024.pdf, p. 8–10 ; reports/Carte1.md', `Contexte de l’étude de Luo et al. (2024) et protocole projet. Article : ${paperPath}; carte de reproductibilité : ${projectPath}/reports/Carte1.md.`);
  card(s, 80, 188, 490, 260, { fill: C.blueLight, stroke: '#C8D9EE' });
  pill(s, 'DOMAINE SOURCE', 105, 208, 170, C.paper, C.blue, { size: 10 });
  addText(s, 'problem-lab', 'Laboratoire', 108, 254, 405, 42, { size: 25, bold: true, color: C.blue });
  addText(s, 'problem-lab-text', 'Sujets observés dans un cadre contrôlé\nEEG + PERCLOS disponibles pour apprendre', 108, 310, 395, 96, { size: 18, color: C.ink, valign: 'middle' });
  card(s, 710, 188, 490, 260, { fill: C.amberLight, stroke: '#F0D8AB' });
  pill(s, 'DOMAINE CIBLE', 735, 208, 160, C.paper, C.amber, { size: 10 });
  addText(s, 'problem-road', 'Conditions réelles', 738, 254, 405, 42, { size: 25, bold: true, color: C.amber });
  addText(s, 'problem-road-text', 'Nouveaux sujets et conditions variables\nEEG pour s’adapter ; PERCLOS pour évaluer', 738, 310, 398, 96, { size: 18, color: C.ink, valign: 'middle' });
  addText(s, 'problem-shift', 'écart de distribution', 506, 280, 270, 36, { size: 14, bold: true, color: C.muted, align: 'center', valign: 'middle' });
  addText(s, 'problem-arrow', '→', 601, 321, 78, 58, { size: 36, bold: true, color: C.teal, align: 'center', valign: 'middle' });
  addRect(s, 'problem-question', 130, 492, 1020, 104, C.dark, { radius: 18 });
  addText(s, 'problem-question-label', 'QUESTION DU PROJET', 158, 506, 240, 24, { size: 11, bold: true, color: '#7CE0D2' });
  addText(s, 'problem-question-text', 'Comment prédire un PERCLOS continu sur un nouveau sujet réel,\net quelle adaptation améliore vraiment la prédiction ?', 158, 534, 940, 48, { size: 20, bold: true, color: C.white, valign: 'middle' });
}

// 4 — Paper context
{
  const s = ppt.slides.add();
  header(s, 4, 'Article', 'Ce que l’article étudie', 'Luo et al. (2024) proposent une adaptation de domaine entre scénarios et entre sujets.', 'Source : R6_Luo2024.pdf, p. 8–12', `Luo et al. (2024), “A Cross-scenario and Cross-subject Domain Adaptation Method for Driving Fatigue Detection”, ${paperPath}, pp. 8–12.`);
  const stats = [['20', 'enregistrements\nlaboratoire', C.blue], ['14', 'enregistrements\nconditions réelles', C.teal], ['18', 'électrodes EEG', C.amber], ['300 Hz', 'fréquence\nd’échantillonnage', C.ink]];
  for (let i=0;i<4;i++) {
    const x=74+i*286; card(s,x,190,258,164,{fill:C.paper,stroke:C.line});
    addText(s,`paper-stat-${i}`,stats[i][0],x+18,207,222,58,{size:31,bold:true,color:stats[i][2],align:'center',valign:'middle'});
    addText(s,`paper-stat-label-${i}`,stats[i][1],x+18,270,222,58,{size:15,bold:true,color:C.muted,align:'center',valign:'middle'});
  }
  card(s, 90, 393, 1100, 188, { fill: C.paper, stroke: C.line });
  addText(s, 'paper-goal-title', 'Objectif de l’article', 120, 420, 360, 32, { size: 21, bold: true, color: C.ink });
  addText(s, 'paper-goal', 'Estimer le PERCLOS à partir de caractéristiques EEG et réduire la perte de performance lorsque changent le scénario et la personne.', 120, 463, 1000, 74, { size: 19, color: C.ink, valign: 'middle' });
  pill(s, 'RÉGRESSION CONTINUE', 120, 540, 240, C.tealLight, C.teal, { size: 10 });
}

// 5 — Article preprocessing
{
  const s = ppt.slides.add();
  header(s, 5, 'Article', 'Du signal EEG aux caractéristiques', 'Le pipeline publié résume chaque fenêtre de 8 secondes par 90 valeurs de DE.', 'Source : R6_Luo2024.pdf, p. 13–14', `Luo et al. (2024), description du prétraitement EEG et des caractéristiques, ${paperPath}, pp. 13–14.`);
  const items = [
    ['EEG', '18 canaux\nà 300 Hz', C.blue], ['Fenêtre', '8 secondes', C.teal], ['Spectre', 'STFT / Hann\npuissance PSD', C.amber], ['Bandes', '5 bandes\n1–50 Hz', C.blue], ['DE', '18 × 5\n= 90 valeurs', C.teal], ['Cible', 'PERCLOS\ncontinu', C.amber],
  ];
  const xs=[68,264,460,656,852,1048];
  items.forEach((it,i)=>{
    card(s,xs[i],219,164,218,{fill:C.paper,stroke:C.line,radius:16});
    addRect(s,`article-step-dot-${i}`,xs[i]+63,240,38,38,it[2],{geometry:'ellipse',radius:19});
    addText(s,`article-step-n-${i}`,String(i+1),xs[i]+63,242,38,33,{size:15,bold:true,color:C.white,align:'center',valign:'middle'});
    addText(s,`article-step-title-${i}`,it[0],xs[i]+12,294,140,30,{size:17,bold:true,color:C.ink,align:'center',valign:'middle'});
    addText(s,`article-step-body-${i}`,it[1],xs[i]+10,330,144,72,{size:14,color:C.muted,align:'center',valign:'middle'});
    if(i<5) addText(s,`article-arrow-${i}`,'→',xs[i]+166,300,28,34,{size:18,bold:true,color:C.teal,align:'center',valign:'middle'});
  });
  addRect(s,'article-pipeline-note',100,489,1080,91,C.blueLight,{radius:16});
  addText(s,'article-pipeline-note-text','Le PERCLOS est une mesure continue de fermeture des yeux. L’article indique un lissage de la série, sans préciser ici le filtre exact dans notre implémentation.',128,507,1025,56,{size:16,color:C.ink,valign:'middle'});
}

// 6 — CS2DA architecture
{
  const s = ppt.slides.add();
  header(s, 6, 'Article', 'CS2DA : le modèle proposé par les auteurs', 'Schéma conceptuel des blocs décrits dans l’article ; ce modèle n’a pas été codé dans notre projet.', 'Source : R6_Luo2024.pdf, p. 13–15', `Luo et al. (2024), architecture CS2DA et fonctions des modules, ${paperPath}, pp. 13–15. Le schéma de cette diapositive est une synthèse visuelle, pas une reproduction exacte des connexions du réseau.`);
  card(s,70,181,345,210,{fill:C.blueLight,stroke:'#C8D9EE'});
  pill(s,'SOURCE',94,198,120,C.paper,C.blue,{size:10});
  addText(s,'arch-source','EEG laboratoire',96,241,285,32,{size:19,bold:true,color:C.blue});
  addText(s,'arch-source-sub','PERCLOS disponible\npour entraîner les régressions source',96,282,285,78,{size:15,color:C.ink,valign:'middle'});
  card(s,463,209,350,150,{fill:C.dark,stroke:C.dark});
  addText(s,'arch-common','CA\nExtracteur commun',488,229,300,82,{size:21,bold:true,color:C.white,align:'center',valign:'middle'});
  addText(s,'arch-shared-note','Représentation EEG partagée',488,321,300,22,{size:12,color:'#B8C6D6',align:'center',valign:'middle'});
  card(s,861,181,345,210,{fill:C.amberLight,stroke:'#F0D8AB'});
  pill(s,'CIBLE',885,198,120,C.paper,C.amber,{size:10});
  addText(s,'arch-target','EEG conditions réelles',887,241,290,32,{size:19,bold:true,color:C.amber});
  addText(s,'arch-target-sub','Données EEG non étiquetées\npour l’adaptation de domaine',887,282,285,78,{size:15,color:C.ink,valign:'middle'});
  addText(s,'arch-left-arrow','→',405,258,62,40,{size:25,bold:true,color:C.teal,align:'center',valign:'middle'});
  addText(s,'arch-right-arrow','→',808,258,62,40,{size:25,bold:true,color:C.teal,align:'center',valign:'middle'});
  const blocks=[['GRL','Alignement adversarial\ndes sujets'],['MK-MMD','Aligne les distributions\nsource / cible'],['CMMD','Aligne les distributions\nconditionnées par PERCLOS'],['RS / RT / RA','Régressions et règles\nde fusion des prédictions']];
  for(let i=0;i<4;i++){
    const x=70+i*285; card(s,x,427,265,151,{fill:C.paper,stroke:C.line,radius:15});
    addText(s,`arch-block-title-${i}`,blocks[i][0],x+18,446,229,32,{size:17,bold:true,color:i===3?C.amber:C.teal,align:'center',valign:'middle'});
    addText(s,`arch-block-body-${i}`,blocks[i][1],x+15,484,235,70,{size:14,color:C.muted,align:'center',valign:'middle'});
  }
}

// 7 — Paper benchmarks
{
  const s = ppt.slides.add();
  header(s, 7, 'Article', 'Les repères publiés par l’article', 'Dans les tableaux 5 et 6, CS2DA avec la règle Max est meilleur que la baseline source-only sur les deux métriques.', 'Source : R6_Luo2024.pdf, tableaux 5–6, p. 16 ; reports/Carte1.md', `Luo et al. (2024), tableaux 5 et 6, p. 16, métriques publiées. Les deux valeurs sont reprises aussi dans ${projectPath}/reports/Carte1.md.`);
  card(s,84,191,525,287,{fill:C.paper,stroke:C.line});
  pill(s,'SANS ADAPTATION',110,214,178,C.blueLight,C.blue,{size:10});
  addText(s,'paper-svr','SVR source-only',112,264,450,42,{size:23,bold:true});
  metricCard(s,110,324,215,'PCC', '0,5236', C.blue, 'plus haut = mieux');
  metricCard(s,348,324,215,'RMSE','0,2106',C.blue,'plus bas = mieux');
  card(s,671,191,525,287,{fill:C.dark,stroke:C.dark});
  pill(s,'CS2DA + FUSION MAX',697,214,210,'#234A63','#8DE6D7',{size:10});
  addText(s,'paper-cs2da','CS2DA avec règle Max',699,264,450,42,{size:22,bold:true,color:C.white});
  metricCard(s,697,324,215,'PCC','0,6636','#8DE6D7','plus haut = mieux');
  metricCard(s,935,324,215,'RMSE','0,1365','#8DE6D7','plus bas = mieux');
  addText(s,'paper-benchmark-caveat','Repères numériques de l’article ; le protocole n’est pas identique au nôtre.',136,534,1000,38,{size:16,bold:true,color:C.red,align:'center',valign:'middle'});
}

// 8 — Our scope
{
  const s = ppt.slides.add();
  header(s, 8, 'Notre projet', 'Ce que nous avons réellement reproduit', 'Le projet reprend des données et des choix de prétraitement de l’étude, puis teste des méthodes plus simples.', 'Source : reports/Carte1.md ; README.md', `Carte de reproductibilité et README du projet : ${projectPath}/reports/Carte1.md et ${projectPath}/README.md.`);
  card(s,80,188,515,365,{fill:C.greenLight,stroke:'#C8E8D5'});
  pill(s,'RÉALISÉ',106,210,120,C.paper,C.green,{size:10});
  addText(s,'scope-done-title','Dans notre projet',108,257,420,40,{size:23,bold:true,color:C.green});
  const done=['Même famille de données SEED-VLA / SEED-VRW','Extraction DE sur 18 canaux et 5 bandes','Baseline Ridge, alpha = 1','Normalisation simple par personne','Essais de calibration 20 % / 80 %'];
  done.forEach((t,i)=>addText(s,`scope-done-${i}`,`•  ${t}`,110,317+i*42,435,35,{size:16,color:C.ink,valign:'middle'}));
  card(s,685,188,515,365,{fill:C.redLight,stroke:'#F0CCCC'});
  pill(s,'NON REPRODUIT',711,210,158,C.paper,C.red,{size:10});
  addText(s,'scope-not-title','Pas implémenté ici',713,257,420,40,{size:23,bold:true,color:C.red});
  const no=['Le réseau CS2DA complet','Les modules GRL, MK-MMD et CMMD','Les régressions et fusions de l’article','Une comparaison contrôlée à protocole identique'];
  no.forEach((t,i)=>addText(s,`scope-no-${i}`,`•  ${t}`,715,317+i*48,435,38,{size:16,color:C.ink,valign:'middle'}));
  addText(s,'scope-bottom','Conclusion de portée : reproduction partielle / expérimentation pédagogique, pas réplication exacte de l’article.',125,586,1020,32,{size:15,bold:true,color:C.muted,align:'center',valign:'middle'});
}

// 9 — Data and preprocessing
{
  const s = ppt.slides.add();
  header(s, 9, 'Notre pipeline', 'Données et synchronisation', 'Une ligne de nos tableaux représente une fenêtre de 8 secondes associée à un PERCLOS.', 'Sources : README.md ; reports/Carte1.md ; src/extract_all.py', `Sources projet : ${projectPath}/README.md, ${projectPath}/reports/Carte1.md et ${projectPath}/src/extract_all.py.`);
  const steps=[['20','sujets / fichiers lab',C.blue],['14','sujets / fichiers real',C.teal],['24 s','début EEG retiré',C.amber],['3','premiers labels retirés',C.blue],['8 s','par fenêtre',C.teal]];
  for(let i=0;i<5;i++){
    const x=65+i*234; card(s,x,210,207,159,{fill:C.paper,stroke:C.line});
    addText(s,`data-step-value-${i}`,steps[i][0],x+15,229,177,54,{size:29,bold:true,color:steps[i][2],align:'center',valign:'middle'});
    addText(s,`data-step-text-${i}`,steps[i][1],x+14,294,179,52,{size:14,bold:true,color:C.muted,align:'center',valign:'middle'});
  }
  card(s,94,418,1092,157,{fill:C.blueLight,stroke:'#C8D9EE'});
  addText(s,'data-sync-title','Synchronisation EEG ↔ PERCLOS',124,442,470,34,{size:20,bold:true,color:C.blue});
  addText(s,'data-sync-body','On retire les premières secondes EEG et les trois premières valeurs PERCLOS, puis on conserve les fenêtres appariées disponibles pour chaque enregistrement.',124,483,1000,61,{size:17,color:C.ink,valign:'middle'});
  pill(s,'20 LAB  +  14 REAL',883,438,250,C.paper,C.blue,{size:11});
}

// 10 — Feature routes
{
  const s = ppt.slides.add();
  header(s, 10, 'Notre pipeline', 'Deux variantes de caractéristiques EEG', 'Les résultats Ridge et MLP ne viennent pas du même fichier de caractéristiques : on les garde séparés.', 'Sources : src/extract_all.py ; src/extract_all_psd.py', `Méthodes des deux pipelines : ${projectPath}/src/extract_all.py et ${projectPath}/src/extract_all_psd.py. Les fichiers processed et processed_psd sont distincts.`);
  card(s,78,190,525,325,{fill:C.paper,stroke:C.line});
  pill(s,'ROUTE RIDGE',103,213,150,C.blueLight,C.blue,{size:10});
  addText(s,'feature-route-a-title','DE depuis la variance',105,260,445,36,{size:22,bold:true,color:C.blue});
  addText(s,'feature-route-a-body','1. Filtrer le signal par bande\n2. Calculer la variance dans la fenêtre\n3. Transformer en DE : 0,5 · ln(2πe · variance)\n4. Concaténer 18 canaux × 5 bandes = 90',106,312,455,155,{size:16,color:C.ink,valign:'middle'});
  card(s,675,190,525,325,{fill:C.paper,stroke:C.line});
  pill(s,'ROUTE MLP / PSD',700,213,175,C.tealLight,C.teal,{size:10});
  addText(s,'feature-route-b-title','DE depuis la puissance spectrale',702,260,445,36,{size:22,bold:true,color:C.teal});
  addText(s,'feature-route-b-body','1. Filtre EEG 0,1–70 Hz\n2. Périodogramme avec fenêtre de Hann\n3. Intégrer la PSD dans chaque bande\n4. Calculer la DE et obtenir 90 valeurs',703,312,455,155,{size:16,color:C.ink,valign:'middle'});
  addText(s,'feature-route-note','La route PSD est plus proche de la description spectrale de l’article, sans être garantie identique à son STFT.',114,550,1050,42,{size:15,bold:true,color:C.muted,align:'center',valign:'middle'});
}

// 11 — Ridge baseline
{
  const s = ppt.slides.add();
  header(s, 11, 'Notre modèle', 'Baseline : Ridge sans adaptation', 'Référence simple pour mesurer le transfert du laboratoire vers chaque sujet réel.', 'Source : src/baseline.py ; results/baseline_sans_adaptation.csv', `Code et résultats : ${projectPath}/src/baseline.py et ${projectPath}/results/baseline_sans_adaptation.csv.`);
  const labels=[['ENTRÉE','90 caractéristiques EEG'],['APPRENTISSAGE','20 enregistrements lab'],['MODÈLE','StandardScaler\n+ Ridge (α = 1)'],['TEST','Chaque sujet real\nséparément']];
  const xs=[84,367,650,933]; const fills=[C.blueLight,C.tealLight,C.amberLight,C.blueLight];
  for(let i=0;i<4;i++){
    card(s,xs[i],244,245,191,{fill:C.paper,stroke:C.line});
    pill(s,labels[i][0],xs[i]+20,263,145,fills[i],i===2?C.amber:i===1?C.teal:C.blue,{size:9});
    addText(s,`ridge-flow-${i}`,labels[i][1],xs[i]+20,319,205,77,{size:17,bold:true,color:C.ink,align:'center',valign:'middle'});
    if(i<3)addText(s,`ridge-flow-arrow-${i}`,'→',xs[i]+245,315,38,40,{size:23,bold:true,color:C.teal,align:'center',valign:'middle'});
  }
  addRect(s,'ridge-no-real-labels',168,492,944,87,C.dark,{radius:16});
  addText(s,'ridge-no-real-labels-text','Les PERCLOS des sujets real ne servent pas à entraîner cette baseline.\nIls servent uniquement à calculer les métriques d’évaluation.',198,508,885,56,{size:17,bold:true,color:C.white,align:'center',valign:'middle'});
}

// 12 — Simple alignment
{
  const s = ppt.slides.add();
  header(s, 12, 'Notre modèle', 'Alignement simple : standardiser sujet par sujet', 'On centre et réduit séparément chaque sujet lab et chaque sujet real avant le Ridge.', 'Source : src/baseline_alignement.py ; reports/Carte1.md', `Code d’alignement : ${projectPath}/src/baseline_alignement.py. Description du protocole : ${projectPath}/reports/Carte1.md.`);
  card(s,85,198,495,230,{fill:C.blueLight,stroke:'#C8D9EE'});
  pill(s,'LAB',111,218,85,C.paper,C.blue,{size:10});
  addText(s,'align-lab-title','Apprendre l’échelle de chaque sujet',112,266,420,36,{size:20,bold:true,color:C.blue});
  addText(s,'align-lab-text','Calculer moyenne et écart-type par personne,\npuis réunir les caractéristiques standardisées\npour entraîner Ridge.',112,315,410,83,{size:16,color:C.ink,valign:'middle'});
  card(s,700,198,495,230,{fill:C.tealLight,stroke:'#BDE7E0'});
  pill(s,'REAL',726,218,90,C.paper,C.teal,{size:10});
  addText(s,'align-real-title','Adapter sans lire le PERCLOS',727,266,420,36,{size:20,bold:true,color:C.teal});
  addText(s,'align-real-text','Calculer moyenne et écart-type du sujet real\nà partir de son EEG, standardiser ses fenêtres,\npuis prédire le PERCLOS.',727,315,410,83,{size:16,color:C.ink,valign:'middle'});
  addText(s,'align-caveat-title','Limite du protocole complet',118,472,430,31,{size:18,bold:true,color:C.red});
  addText(s,'align-caveat','Dans ce CSV, les statistiques real utilisent toute la série EEG du sujet, y compris les fenêtres ensuite évaluées : c’est non supervisé, mais transductif.',119,509,1038,64,{size:16,color:C.ink,valign:'middle'});
}

// 13 — Calibration protocols
{
  const s = ppt.slides.add();
  header(s, 13, 'Protocoles', 'Deux expériences de calibration à ne pas confondre', 'Dans les deux cas, les 80 % de fin restent réservés au test.', 'Sources : src/check_calibration.py ; src/extension_calibration.py', `Code des protocoles : ${projectPath}/src/check_calibration.py (EEG non étiqueté) et ${projectPath}/src/extension_calibration.py (PERCLOS étiqueté).`);
  card(s,78,192,530,360,{fill:C.blueLight,stroke:'#C8D9EE'});
  pill(s,'A  •  NON SUPERVISÉE',103,216,220,C.paper,C.blue,{size:10});
  addText(s,'cal-a-title','20 % EEG',104,270,445,40,{size:24,bold:true,color:C.blue});
  addText(s,'cal-a-copy','Les 20 % du début servent à estimer moyenne / écart-type.\n\nAucun PERCLOS réel n’est utilisé pour l’adaptation.\n\nTest : les 80 % restants.',105,322,450,150,{size:17,color:C.ink,valign:'middle'});
  pill(s,'TEST 80 %',105,495,140,C.paper,C.blue,{size:10});
  card(s,672,192,530,360,{fill:C.amberLight,stroke:'#F0D8AB'});
  pill(s,'B  •  SUPERVISÉE',697,216,190,C.paper,C.amber,{size:10});
  addText(s,'cal-b-title','20 % EEG + PERCLOS',698,270,455,40,{size:24,bold:true,color:C.amber});
  addText(s,'cal-b-copy','Les 20 % du début et leurs labels servent à ajouter des exemples d’apprentissage.\n\nLe modèle est réentraîné avec lab + ce début real.\n\nTest : les 80 % restants.',699,322,450,150,{size:17,color:C.ink,valign:'middle'});
  pill(s,'TEST 80 %',699,495,140,C.paper,C.amber,{size:10});
  addText(s,'calaution','Le protocole B demande les premiers labels PERCLOS de la nouvelle personne ; il est plus informé que le protocole A.',117,580,1050,32,{size:15,bold:true,color:C.muted,align:'center',valign:'middle'});
}

// 14 — MLP architecture
{
  const s = ppt.slides.add();
  header(s, 14, 'Notre modèle', 'MLP : choix d’architecture et de paramètres', 'Un perceptron multicouche a aussi été testé sur la variante PSD des caractéristiques.', 'Sources : src/mlp_comparison.py ; src/mlp_extension_calibration.py', `Code MLP : ${projectPath}/src/mlp_comparison.py, ${projectPath}/src/mlp_check_calibration.py et ${projectPath}/src/mlp_extension_calibration.py. Ces scripts lisent results/processed_psd.`);
  card(s,80,194,505,326,{fill:C.paper,stroke:C.line});
  addText(s,'mlp-title','MLPRegressor',108,222,430,42,{size:27,bold:true,color:C.teal});
  addText(s,'mlp-architecture','90 caractéristiques  →  64 neurones  →  32 neurones  →  PERCLOS',109,282,435,64,{size:17,bold:true,color:C.ink,valign:'middle'});
  addText(s,'mlp-params','Régularisation α = 0,001\nMaximum 300 itérations\nGraine aléatoire : 0\nStandardisation des caractéristiques',109,370,430,112,{size:16,color:C.muted,valign:'middle'});
  card(s,665,194,535,326,{fill:C.tealLight,stroke:'#BDE7E0'});
  pill(s,'ROUTE PSD',692,220,130,C.paper,C.teal,{size:10});
  addText(s,'mlp-choice-title','Pourquoi le présenter séparément ?',693,270,455,34,{size:20,bold:true,color:C.teal});
  addText(s,'mlp-choice-copy','Les scripts MLP lisent `results/processed_psd`, construits avec une PSD Hann.\n\nLes scripts Ridge principaux lisent `results/processed`, construits à partir de la variance filtrée.\n\nLes comparaisons MLP ↔ Ridge ne sont donc pas une ablation à caractéristiques constantes.',694,317,456,158,{size:15,color:C.ink,valign:'middle'});
}

// 15 — Ridge full alignment results
{
  const s = ppt.slides.add();
  header(s, 15, 'Résultats Ridge', 'Alignement complet : petite amélioration des moyennes', 'Moyennes sur 14 sujets real ; l’alignement utilise les statistiques EEG de chaque série complète.', 'Source : results/baseline_sans_adaptation.csv ; results/baseline_alignement.csv', `Résultats bruts sur 14 sujets : ${projectPath}/results/baseline_sans_adaptation.csv et ${projectPath}/results/baseline_alignement.csv. Moyenne et écart-type calculés sur les valeurs par sujet.`);
  comparisonPanel(s,80,193,520,290,'Ridge sans adaptation','0,183 ± 0,075','0,235 ± 0,275',C.blue,'Écart-type entre sujets indiqué après ±');
  comparisonPanel(s,680,193,520,290,'Ridge + alignement','0,175 ± 0,079','0,251 ± 0,260',C.teal,'RMSE baisse de 0,008 ; PCC moyen monte de 0,015');
  addRect(s,'ridge-full-takeaway',135,521,1010,82,C.greenLight,{radius:16});
  addText(s,'ridge-full-takeaway-text','Lecture : gain moyen modeste sur les deux métriques, mais dispersion inter-sujets importante.',163,535,956,48,{size:17,bold:true,color:C.green,align:'center',valign:'middle'});
}

// 16 — Ridge unlabeled calibration results
{
  const s = ppt.slides.add();
  header(s, 16, 'Résultats Ridge', 'Calibration non supervisée sur 20 % EEG : résultat mitigé', 'Comparaison sur les 80 % restants ; aucun PERCLOS du début n’est donné au modèle.', 'Source : results/calibration_check.csv ; src/check_calibration.py', `Résultats par sujet : ${projectPath}/results/calibration_check.csv; protocole : ${projectPath}/src/check_calibration.py. Moyenne et écart-type sur 14 sujets.`);
  comparisonPanel(s,80,193,520,290,'Sans calibration','0,188 ± 0,084','0,209 ± 0,262',C.blue,'Référence entraînée uniquement sur lab');
  comparisonPanel(s,680,193,520,290,'Avec stats des 20 % EEG','0,183 ± 0,065','0,184 ± 0,233',C.amber,'RMSE baisse ; PCC moyen baisse aussi');
  addRect(s,'ridge-unsup-result',141,521,998,82,C.amberLight,{radius:16});
  addText(s,'ridge-unsup-result-text','Conclusion : mieux en erreur absolue moyenne, moins bien pour suivre les variations sujet par sujet.',166,535,948,48,{size:17,bold:true,color:C.amber,align:'center',valign:'middle'});
}

// 17 — Ridge supervised calibration
{
  const s = ppt.slides.add();
  header(s, 17, 'Résultats Ridge', 'Ridge supervisé : léger gain sur les deux métriques', 'On ajoute au Ridge les 20 % du début et leurs PERCLOS, puis on teste sur les 80 % restants.', 'Source : results/extension_calibration.csv ; src/extension_calibration.py', `Résultats : ${projectPath}/results/extension_calibration.csv; méthode : ${projectPath}/src/extension_calibration.py.`);
  comparisonPanel(s,80,193,520,290,'Sans calibration','0,188 ± 0,084','0,209 ± 0,262',C.blue,'Test sur les 80 % de fin');
  comparisonPanel(s,680,193,520,290,'Avec 20 % labellisés','0,185 ± 0,081','0,228 ± 0,241',C.teal,'RMSE −0,003 ; PCC +0,019');
  addRect(s,'ridge-sup-result',141,521,998,82,C.tealLight,{radius:16});
  addText(s,'ridge-sup-result-text','Conclusion : petite amélioration moyenne des deux scores ; elle coûte les premiers labels PERCLOS de la personne.',166,535,948,48,{size:16,bold:true,color:C.teal,align:'center',valign:'middle'});
}

// 18 — MLP full alignment
{
  const s = ppt.slides.add();
  header(s, 18, 'Résultats MLP / PSD', 'MLP + alignement par personne : RMSE nettement réduit', 'Comparaison MLP sans adaptation vs statistiques EEG complètes de chaque sujet real.', 'Source : results/mlp_psd_comparison.csv ; src/mlp_comparison.py', `Résultats MLP PSD : ${projectPath}/results/mlp_psd_comparison.csv. Code : ${projectPath}/src/mlp_comparison.py. Moyenne et écart-type sur 14 sujets.`);
  comparisonPanel(s,80,193,520,290,'MLP sans adaptation','0,378 ± 0,146','0,049 ± 0,262',C.blue,'Route PSD ; test de chaque sujet réel');
  comparisonPanel(s,680,193,520,290,'MLP + alignement','0,217 ± 0,064','0,142 ± 0,148',C.teal,'Baisse RMSE ≈ 43 % ; PCC moyen progresse');
  addRect(s,'mlp-align-result',141,521,998,82,C.greenLight,{radius:16});
  addText(s,'mlp-align-result-text','Lecture : l’alignement aide nettement le MLP, mais son RMSE moyen reste au-dessus du Ridge aligné (0,175).',165,535,951,48,{size:16,bold:true,color:C.green,align:'center',valign:'middle'});
}

// 19 — MLP 20% unsupervised calibration
{
  const s = ppt.slides.add();
  header(s, 19, 'Résultats MLP / PSD', 'MLP + 20 % EEG : RMSE baisse, PCC en léger recul', 'La normalisation est estimée sur le début uniquement ; évaluation sur la suite.', 'Source : results/mlp_psd_check_calibration.csv ; src/mlp_check_calibration.py', `Résultats : ${projectPath}/results/mlp_psd_check_calibration.csv; code : ${projectPath}/src/mlp_check_calibration.py. Moyenne et écart-type sur 14 sujets.`);
  comparisonPanel(s,80,193,520,290,'MLP de référence','0,386 ± 0,160','0,029 ± 0,264',C.blue,'Période de test : 80 % finaux');
  comparisonPanel(s,680,193,520,290,'Alignement depuis 20 % EEG','0,276 ± 0,108','−0,014 ± 0,133',C.amber,'RMSE −0,110 ; PCC baisse de 0,043');
  addRect(s,'mlp-unsup-result',141,521,998,82,C.amberLight,{radius:16});
  addText(s,'mlp-unsup-result-text','Conclusion : les prédictions sont en moyenne plus proches, mais la corrélation moyenne ne s’améliore pas.',166,535,948,48,{size:17,bold:true,color:C.amber,align:'center',valign:'middle'});
}

// 20 — MLP supervised calibration
{
  const s = ppt.slides.add();
  header(s, 20, 'Résultats MLP / PSD', 'MLP + premiers labels PERCLOS : forte baisse du RMSE', 'Le modèle apprend aussi sur les 20 % initiaux étiquetés ; les 80 % restants restent le test.', 'Source : results/mlp_psd_extension_calibration.csv ; src/mlp_extension_calibration.py', `Résultats : ${projectPath}/results/mlp_psd_extension_calibration.csv; code : ${projectPath}/src/mlp_extension_calibration.py. Moyenne et écart-type sur 14 sujets.`);
  comparisonPanel(s,80,193,520,290,'MLP sans calibration','0,386 ± 0,160','0,029 ± 0,264',C.blue,'Test sur les 80 % de fin');
  comparisonPanel(s,680,193,520,290,'MLP avec 20 % labellisés','0,214 ± 0,110','0,151 ± 0,258',C.teal,'RMSE −0,172 ; PCC +0,121');
  addRect(s,'mlp-sup-result',141,521,998,82,C.tealLight,{radius:16});
  addText(s,'mlp-sup-result-text','Conclusion : amélioration moyenne marquée sur ce protocole ; elle exige les labels PERCLOS du début.',166,535,948,48,{size:17,bold:true,color:C.teal,align:'center',valign:'middle'});
}

// 21 — Article vs project
{
  const s = ppt.slides.add();
  header(s, 21, 'Comparaison', 'Nos résultats et ceux de l’article : lire avec prudence', 'Valeurs moyennes ou publiées ; modèles, caractéristiques et découpage ne sont pas identiques.', 'Sources : R6_Luo2024.pdf, tab. 5–6 ; CSV de résultats du projet', `Article : ${paperPath}, tableaux 5–6, p. 16. Projet : résultats CSV cités sur les diapositives précédentes. Comparaison numérique indicative uniquement, car protocoles et modèles diffèrent.`);
  const x=[80,500,680,860,1100];
  addText(s,'cmp-head-method','Méthode',x[0],180,390,34,{size:13,bold:true,color:C.muted,valign:'middle'});
  addText(s,'cmp-head-rmse','RMSE ↓',x[1],180,150,34,{size:13,bold:true,color:C.muted,align:'center',valign:'middle'});
  addText(s,'cmp-head-pcc','PCC ↑',x[2],180,150,34,{size:13,bold:true,color:C.muted,align:'center',valign:'middle'});
  addText(s,'cmp-head-data','Protocole',x[3],180,325,34,{size:13,bold:true,color:C.muted,align:'center',valign:'middle'});
  const rows=[
    ['Article • SVR source-only','0,2106','0,5236','Valeur publiée'],
    ['Article • CS2DA Max','0,1365','0,6636','Valeur publiée'],
    ['Projet • Ridge aligné','0,1755','0,2508','EEG real complet, sans labels'],
    ['Projet • Ridge calibré','0,1848','0,2277','20 % labellisés → test 80 %'],
    ['Projet • MLP PSD calibré','0,2139','0,1506','20 % labellisés → test 80 %'],
  ];
  for(let i=0;i<rows.length;i++){
    const y=224+i*65; const fill=i<2?C.blueLight:(i===3?C.tealLight:C.paper);
    addRect(s,`cmp-row-${i}`,76,y,1128,54,fill,{radius:10});
    addText(s,`cmp-method-${i}`,rows[i][0],93,y+8,394,38,{size:14,bold:true,color:i===1?C.blue:C.ink,valign:'middle'});
    addText(s,`cmp-rmse-${i}`,rows[i][1],505,y+8,140,38,{size:15,bold:true,color:C.ink,align:'center',valign:'middle'});
    addText(s,`cmp-pcc-${i}`,rows[i][2],685,y+8,140,38,{size:15,bold:true,color:C.ink,align:'center',valign:'middle'});
    addText(s,`cmp-protocol-${i}`,rows[i][3],850,y+8,335,38,{size:13,color:C.muted,align:'center',valign:'middle'});
  }
  addText(s,'cmp-caveat','Numériquement, CS2DA Max a les meilleures valeurs des lignes présentées. Cela ne démontre pas une supériorité directe à protocole contrôlé.',106,569,1068,55,{size:16,bold:true,color:C.red,align:'center',valign:'middle'});
}

// 22 — Conclusions and limitations
{
  const s = ppt.slides.add();
  header(s, 22, 'Conclusion', 'Ce qu’on peut conclure honnêtement', 'Les résultats répondent partiellement à la question : l’adaptation peut aider, mais pas de manière uniforme.', 'Sources : résultats projet ; reports/Carte1.md ; R6_Luo2024.pdf', `Synthèse des CSV du dossier ${projectPath}/results, de la carte ${projectPath}/reports/Carte1.md et des repères de l’article ${paperPath}.`);
  const bullets=[
    ['1','Le Ridge aligné améliore légèrement les deux scores : RMSE 0,183→0,175 ; PCC 0,235→0,251.'],
    ['2','La calibration Ridge sans labels donne un compromis : RMSE ↓, mais PCC ↓.'],
    ['3','Les labels des 20 % initiaux aident un peu le Ridge et davantage le MLP dans la route PSD.'],
    ['4','La variabilité entre sujets reste forte ; certaines corrélations sont faibles ou négatives.'],
  ];
  for(let i=0;i<4;i++){
    const y=185+i*83; card(s,84,y,1110,68,{fill:C.paper,stroke:C.line,radius:14});
    addRect(s,`conclusion-number-bg-${i}`,104,y+15,38,38,i===2?C.amber:C.teal,{geometry:'ellipse',radius:19});
    addText(s,`conclusion-number-${i}`,bullets[i][0],104,y+16,38,34,{size:15,bold:true,color:C.white,align:'center',valign:'middle'});
    addText(s,`conclusion-line-${i}`,bullets[i][1],162,y+11,1002,46,{size:16,bold:i===0,color:C.ink,valign:'middle'});
  }
  addRect(s,'conclusion-final',135,540,1012,76,C.dark,{radius:16});
  addText(s,'conclusion-final-text','Nous n’avons pas reproduit CS2DA. Nos résultats comparent nos méthodes,\nsans prouver qu’elles dépassent le modèle de l’article.',160,553,962,50,{size:17,bold:true,color:C.white,align:'center',valign:'middle'});
}

// 23 — References
{
  const s = ppt.slides.add();
  header(s, 23, 'Références', 'Sources et traçabilité', 'Les valeurs affichées proviennent des fichiers du projet ou des tableaux de l’article cité.', 'Référence article + fichiers de protocole et résultats du projet', `Références complètes et chemins : ${paperPath}; ${projectPath}/README.md; ${projectPath}/reports/Carte1.md; ${projectPath}/reports/extension.md; scripts et CSV détaillés ci-dessous.`);
  card(s,80,185,1120,141,{fill:C.blueLight,stroke:'#C8D9EE'});
  addText(s,'ref-paper-head','ARTICLE',105,205,205,26,{size:11,bold:true,color:C.blue});
  addText(s,'ref-paper','Luo et al. (2024). “A Cross-scenario and Cross-subject Domain Adaptation Method for Driving Fatigue Detection.” Repères : tableaux 5–6, p. 16 ; méthode : pp. 13–15.',105,238,1060,62,{size:15,bold:true,color:C.ink,valign:'middle'});
  card(s,80,350,535,248,{fill:C.paper,stroke:C.line});
  addText(s,'ref-project-head','PROTOCOLE / MÉTHODES',105,372,440,28,{size:11,bold:true,color:C.teal});
  addText(s,'ref-project','README.md\nreports/Carte1.md\nsrc/extract_all.py • extract_all_psd.py\nsrc/baseline.py • baseline_alignement.py\nsrc/check_calibration.py • extension_calibration.py\nsrc/mlp_comparison.py • mlp_extension_calibration.py',105,410,455,166,{size:14,color:C.ink,valign:'middle'});
  card(s,665,350,535,248,{fill:C.paper,stroke:C.line});
  addText(s,'ref-results-head','RÉSULTATS UTILISÉS',690,372,440,28,{size:11,bold:true,color:C.amber});
  addText(s,'ref-results','baseline_sans_adaptation.csv\nbaseline_alignement.csv\ncalibration_check.csv • extension_calibration.csv\nmlp_psd_comparison.csv\nmlp_psd_check_calibration.csv\nmlp_psd_extension_calibration.csv',690,410,455,166,{size:14,color:C.ink,valign:'middle'});
}

await fs.mkdir(renderDir, { recursive: true });
await fs.mkdir(outputDir, { recursive: true });
for (let i=0;i<ppt.slides.items.length;i++) {
  const slide=ppt.slides.items[i];
  const png=await ppt.export({slide,format:'png',scale:1});
  await fs.writeFile(path.join(renderDir,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
const pptx=await PresentationFile.exportPptx(ppt);
await pptx.save(candidatePath);
const result=await finalizePresentation({
  requestedSlideCount:22,
  workspaceDir:root,
  candidatePath,
  finalPath,
  pythonExecutable:path.join(runtimeRoot,'python','python.exe'),
  integrityValidatorPath:path.join(skillDir,'container_tools','inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(skillDir,'container_tools','inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000'],
  requiredNativeTableOwnerSlides:[],
  requiredNativeChartOwnerSlides:[],
  fontPolicy:{basis:'default'},
  verifyArtifactToolImport:true,
  receiptPath,
});
console.log(JSON.stringify({finalPath,receiptPath,slideCount:ppt.slides.items.length,fontFamily,result},null,2));
