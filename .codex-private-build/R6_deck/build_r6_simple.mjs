import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const root='C:/Users/ettaz/OneDrive/Documents/ChatGPT/labiod';
const build=path.join(root,'.codex-private-build','R6_deck');
const renderDir=path.join(build,'simple_rendered');
const candidate=path.join(build,'simple_candidate.pptx');
const paper='C:/Users/ettaz/OneDrive/Documents/Labidprojet/articles/articles/R6_Luo2024.pdf';
const project='C:/Users/ettaz/OneDrive/Documents/Labidprojet/projet_R6';
const runtime='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt/dependencies';
const skill='C:/Users/ettaz/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.10127/skills/presentations';
const {Presentation,PresentationFile}=await import(pathToFileURL(path.join(runtime,'node','node_modules','@oai','artifact-tool','dist','artifact_tool.mjs')).href);
const {resolvePresentationFont}=await import(pathToFileURL(path.join(skill,'container_tools','artifact_tool_utils.mjs')).href);
const font=resolvePresentationFont();
const K={bg:'#F5F8FC',white:'#FFFFFF',ink:'#15243A',muted:'#53667C',line:'#D9E2EC',navy:'#0B1628',navy2:'#132942',teal:'#0D9488',tealL:'#DDF4F0',blue:'#3978C5',blueL:'#E7F0FB',amber:'#D98B18',amberL:'#FFF1D8',red:'#C65353',redL:'#FBE9E9',green:'#17805D',greenL:'#E2F4E9',grey:'#EEF2F6'};
const ppt=Presentation.create({slideSize:{width:1280,height:720}});

function rect(slide,name,x,y,w,h,fill,{stroke='none',radius=16,geometry='roundRect'}={}){
  try { return slide.shapes.add({geometry,name,position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:stroke,width:stroke==='none'?0:1},...(geometry==='ellipse'||radius<=0?{}:{borderRadius:radius})}); }
  catch(e) { console.error('SHAPE ADD FAILED',name,geometry,x,y,w,h,radius); throw e; }
}
function txt(slide,name,value,x,y,w,h,{size=19,color=K.ink,bold=false,align='left',valign='top',italic=false}={}){
  let sh; try { sh=slide.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}}); }
  catch(e) { console.error('TEXT ADD FAILED',name,x,y,w,h); throw e; }
  sh.text=value; sh.text.style={typeface:font,fontSize:`${size}pt`,color,bold,italic,alignment:align,verticalAlignment:valign,wrap:'square',autoFit:'shrinkText',insets:0}; return sh;
}
function pill(slide,label,x,y,w,{fill=K.tealL,color=K.teal,size=11}={}){
  rect(slide,`pill-${label}`,x,y,w,28,fill,{radius:14}); txt(slide,`pill-text-${label}`,label,x+8,y+3,w-16,22,{size,color,bold:true,align:'center',valign:'middle'});
}
function card(slide,name,x,y,w,h,{fill=K.white,stroke=K.line,radius=18}={}){return rect(slide,name,x,y,w,h,fill,{stroke,radius});}
function foot(slide,n,source,dark=false){
  const col=dark?'#AAB8C9':'#718196'; const ln=dark?'#2B4058':K.line;
  rect(slide,`foot-line-${n}`,64,676,1152,1,ln,{radius:0});
  txt(slide,`foot-source-${n}`,source,68,682,1050,22,{size:9,color:col,valign:'middle'});
  txt(slide,`foot-num-${n}`,String(n).padStart(2,'0'),1150,682,62,22,{size:10,color:col,bold:true,align:'right',valign:'middle'});
}
function note(slide,text){slide.speakerNotes.text=text;}
function base(slide,n,section,title,subtitle,source,notes){
  slide.background.fill=K.bg;
  const pw=Math.min(300,50+section.length*10);
  pill(slide,section.toUpperCase(),66,22,pw,{fill:K.tealL,color:K.teal,size:10});
  txt(slide,`title-${n}`,title,66,59,1148,47,{size:31,color:K.ink,bold:true,valign:'middle'});
  txt(slide,`sub-${n}`,subtitle.replace(/[.。]$/,''),68,108,1135,42,{size:18,color:K.muted,valign:'middle'});
  rect(slide,`rule-${n}`,66,155,1148,2,K.line,{radius:0});
  foot(slide,n,source); note(slide,notes);
}
function metric(slide,name,x,y,w,label,value,color,sub=''){
  txt(slide,`${name}-label`,label,x,y,w,24,{size:14,color:K.muted,bold:true});
  txt(slide,`${name}-value`,value,x,y+26,w,44,{size:value.length>12?25:29,color,bold:true,valign:'middle'});
  if(sub)txt(slide,`${name}-sub`,sub,x,y+72,w,24,{size:12,color:K.muted,valign:'middle'});
}
function resultPanel(slide,name,x,y,w,h,title,rmse,pcc,accent,detail){
  card(slide,name,x,y,w,h,{fill:K.white});
  rect(slide,`${name}-bar`,x,y,7,h,accent,{radius:3});
  txt(slide,`${name}-title`,title,x+22,y+17,w-44,32,{size:20,bold:true,valign:'middle'});
  metric(slide,`${name}-rmse`,x+22,y+66,210,'RMSE ↓',rmse,accent,'plus petit = mieux');
  metric(slide,`${name}-pcc`,x+250,y+66,w-275,'PCC moyen ↑',pcc,accent,'plus grand = mieux');
  txt(slide,`${name}-detail`,detail,x+22,y+h-40,w-44,27,{size:13,color:K.muted,valign:'middle'});
}

// 1. Cover
{
 const s=ppt.slides.add(); s.background.fill=K.navy;
 pill(s,'PROJET R6',72,68,144,{fill:'#1C3B56',color:'#87E3D7',size:11});
 txt(s,'cover-title','Prédire la somnolence\nà partir de l’EEG',72,154,625,150,{size:43,color:K.white,bold:true,valign:'middle'});
 txt(s,'cover-sub','Notre projet, l’article de référence et les résultats obtenus',76,329,590,70,{size:21,color:'#C2D0DE',valign:'middle'});
 txt(s,'cover-small','INTRODUCTION  •  MÉTHODES  •  RÉSULTATS  •  CONCLUSION',78,444,600,34,{size:12,color:'#87E3D7',bold:true,valign:'middle'});
 card(s,'cover-signal-panel',744,128,440,355,{fill:K.navy2,stroke:'#2B4965',radius:22});
 s.shapes.add({geometry:'custom',name:'cover-eeg-wave',position:{left:785,top:198,width:356,height:145},fill:'none',line:{style:'solid',fill:'#3BD0BC',width:4},customPaths:[{width:356,height:145,commands:[{moveTo:{x:0,y:76}},{lineTo:{x:50,y:76}},{lineTo:{x:70,y:54}},{lineTo:{x:94,y:98}},{lineTo:{x:120,y:20}},{lineTo:{x:144,y:126}},{lineTo:{x:165,y:72}},{lineTo:{x:194,y:76}},{lineTo:{x:241,y:76}},{lineTo:{x:262,y:50}},{lineTo:{x:284,y:103}},{lineTo:{x:309,y:23}},{lineTo:{x:332,y:118}},{lineTo:{x:356,y:76}}]}]});
 const parts=[['EEG',770,120],['DE',930,100],['PERCLOS',1070,105]];
 for(const [label,x,w] of parts){rect(s,`cover-${label}`,x,392,w,52,'#1B3A55',{radius:14});txt(s,`cover-${label}-txt`,label,x+6,399,w-12,38,{size:label==='PERCLOS'?10:15,color:K.white,bold:true,align:'center',valign:'middle'});}
 txt(s,'cover-arrow1','→',892,399,34,38,{size:22,color:'#87E3D7',bold:true,align:'center',valign:'middle'}); txt(s,'cover-arrow2','→',1032,399,34,38,{size:22,color:'#87E3D7',bold:true,align:'center',valign:'middle'});
 foot(s,1,'Projet R6 • estimation du PERCLOS par EEG',true); note(s,`Présentation fondée sur le projet ${project} et l’article ${paper}.`);
}

// 2. Introduction and subject
{
 const s=ppt.slides.add();
 base(s,2,'Introduction','De quoi parle ce projet ?','On cherche à mesurer la somnolence à partir de l’activité cérébrale.', 'Sources : README.md ; R6_Luo2024.pdf',`Introduction au sujet. Projet : ${project}/README.md. Article de référence : ${paper}.`);
 const xs=[80,460,840], colors=[K.blue,K.teal,K.amber], titles=['EEG','Somnolence','PERCLOS'];
 const bodies=['L’électroencéphalogramme enregistre l’activité électrique du cerveau.','La fatigue peut modifier les signaux EEG et diminuer la vigilance.','Mesure continue de la fermeture des yeux, utilisée comme indicateur de fatigue.'];
 for(let i=0;i<3;i++){card(s,`intro-card-${i}`,xs[i],205,340,220,{fill:K.white});pill(s,`${i+1}`,xs[i]+22,226,42,{fill:colors[i],color:K.white,size:12});txt(s,`intro-title-${i}`,titles[i],xs[i]+22,287,290,38,{size:24,bold:true,color:colors[i],valign:'middle'});txt(s,`intro-body-${i}`,bodies[i],xs[i]+22,339,290,62,{size:18,color:K.ink,valign:'middle'});}
 card(s,'intro-objective',132,474,1016,107,{fill:K.navy,stroke:K.navy});
 txt(s,'intro-objective-label','NOTRE OBJECTIF',158,489,250,22,{size:11,bold:true,color:'#87E3D7'});
 txt(s,'intro-objective-text','Prédire la valeur continue du PERCLOS à partir de l’EEG.',158,519,930,42,{size:23,bold:true,color:K.white,valign:'middle'});
}

// 3. Problem
{
 const s=ppt.slides.add();
 base(s,3,'Problématique','Le défi : généraliser à une nouvelle personne','Un modèle appris au laboratoire doit fonctionner dans des conditions réelles.', 'Source : R6_Luo2024.pdf ; reports/Carte1.md',`Problématique de transfert entre laboratoire et conditions réelles, ${paper}; protocole du projet : ${project}/reports/Carte1.md.`);
 card(s,'problem-source',90,205,440,205,{fill:K.blueL,stroke:'#C8D9EE'});pill(s,'APPRENTISSAGE',116,224,160,{fill:K.white,color:K.blue});txt(s,'problem-source-title','Laboratoire',116,276,360,38,{size:25,bold:true,color:K.blue});txt(s,'problem-source-body','Des sujets enregistrés en cadre contrôlé',116,325,360,46,{size:19,color:K.ink,valign:'middle'});
 txt(s,'problem-transfer','→',572,264,136,68,{size:40,bold:true,color:K.teal,align:'center',valign:'middle'});
 card(s,'problem-target',750,205,440,205,{fill:K.amberL,stroke:'#F0D8AB'});pill(s,'ÉVALUATION',776,224,128,{fill:K.white,color:K.amber});txt(s,'problem-target-title','Conditions réelles',776,276,360,38,{size:25,bold:true,color:K.amber});txt(s,'problem-target-body','De nouveaux sujets et des signaux différents',776,325,360,46,{size:19,color:K.ink,valign:'middle'});
 card(s,'problem-question',130,464,1020,106,{fill:K.navy,stroke:K.navy});txt(s,'problem-q-label','QUESTION DU PROJET',158,479,290,22,{size:11,bold:true,color:'#87E3D7'});txt(s,'problem-q','L’adaptation améliore-t-elle la prédiction du PERCLOS ?',158,510,940,44,{size:22,bold:true,color:K.white,valign:'middle'});
}

// 4. Article intro
{
 const s=ppt.slides.add();
 base(s,4,'Article','Ce que l’article a réalisé','Luo et al. (2024) étudient l’adaptation entre scénarios et entre sujets.', 'Source : R6_Luo2024.pdf, p. 8–16',`Luo et al. (2024), “A Cross-scenario and Cross-subject Domain Adaptation Method for Driving Fatigue Detection”, ${paper}, pp. 8–16.`);
 const items=[['20','sujets laboratoire',K.blue],['14','sujets réels',K.teal],['18','électrodes EEG',K.amber],['300 Hz','échantillonnage',K.ink]];
 for(let i=0;i<4;i++){const x=74+i*286;card(s,`paper-data-${i}`,x,205,258,150,{fill:K.white});txt(s,`paper-data-val-${i}`,items[i][0],x+16,224,226,52,{size:30,bold:true,color:items[i][2],align:'center',valign:'middle'});txt(s,`paper-data-label-${i}`,items[i][1],x+16,284,226,34,{size:16,bold:true,color:K.muted,align:'center',valign:'middle'});}
 card(s,'paper-goal',105,409,1070,148,{fill:K.blueL,stroke:'#C8D9EE'});txt(s,'paper-goal-title','But de l’étude',134,430,330,31,{size:20,bold:true,color:K.blue});txt(s,'paper-goal-copy','Estimer le PERCLOS avec l’EEG et limiter la baisse de performance quand changent la personne ou le scénario.',134,474,1000,54,{size:20,color:K.ink,valign:'middle'});
}

// 5. Paper model
{
 const s=ppt.slides.add();
 base(s,5,'Article','Le modèle de l’article : CS2DA','Il aligne les représentations EEG des domaines source et cible, puis combine plusieurs prédictions.', 'Source : R6_Luo2024.pdf, p. 13–15',`Architecture de CS2DA, ${paper}, pp. 13–15. Le schéma est conceptuel et ne prétend pas reproduire chaque connexion du réseau.`);
 card(s,'cs-source',78,190,300,116,{fill:K.blueL,stroke:'#C8D9EE'});txt(s,'cs-source-title','EEG laboratoire',98,207,260,32,{size:19,bold:true,color:K.blue,align:'center',valign:'middle'});txt(s,'cs-source-body','avec PERCLOS',98,246,260,28,{size:16,color:K.ink,align:'center',valign:'middle'});
 card(s,'cs-target',78,350,300,116,{fill:K.amberL,stroke:'#F0D8AB'});txt(s,'cs-target-title','EEG réel',98,367,260,32,{size:19,bold:true,color:K.amber,align:'center',valign:'middle'});txt(s,'cs-target-body','sans PERCLOS de test',98,406,260,28,{size:16,color:K.ink,align:'center',valign:'middle'});
 txt(s,'cs-arrow1','→',392,270,68,46,{size:28,bold:true,color:K.teal,align:'center',valign:'middle'});txt(s,'cs-arrow2','→',392,383,68,46,{size:28,bold:true,color:K.teal,align:'center',valign:'middle'});
 card(s,'cs-common',465,239,250,184,{fill:K.navy,stroke:K.navy});txt(s,'cs-common-title','CA',489,260,202,36,{size:26,bold:true,color:K.white,align:'center',valign:'middle'});txt(s,'cs-common-body','Extracteur\ncommun',489,308,202,70,{size:18,bold:true,color:K.white,align:'center',valign:'middle'});
 txt(s,'cs-arrow3','→',722,305,62,48,{size:28,bold:true,color:K.teal,align:'center',valign:'middle'});
 card(s,'cs-output',786,239,410,184,{fill:K.tealL,stroke:'#BDE7E0'});txt(s,'cs-output-title','Alignement + prédiction',808,260,366,36,{size:20,bold:true,color:K.teal,align:'center',valign:'middle'});txt(s,'cs-output-body','GRL : aide à ignorer l’identité des sujets\nMK-MMD / CMMD : rapprochent labo et réel\nRS / RT / RA : prédisent et combinent',808,307,366,86,{size:15,color:K.ink,align:'center',valign:'middle'});
 card(s,'cs-warning',168,515,944,62,{fill:K.redL,stroke:'#F0CCCC',radius:14});txt(s,'cs-warning-text','Ce modèle CS2DA n’a pas été reproduit dans notre projet.',192,527,896,36,{size:19,bold:true,color:K.red,align:'center',valign:'middle'});
}

// 6. Scope
{
 const s=ppt.slides.add();
 base(s,6,'Notre projet','Ce que nous avons fait — et ce que nous n’avons pas fait','Nous comparons des modèles simples sur les données du projet.', 'Sources : reports/Carte1.md ; README.md',`Portée du travail : ${project}/reports/Carte1.md et ${project}/README.md.`);
 card(s,'scope-done',82,197,520,337,{fill:K.greenL,stroke:'#C8E8D5'});pill(s,'RÉALISÉ',110,219,122,{fill:K.white,color:K.green});txt(s,'scope-done-title','Nos essais',110,267,420,38,{size:23,bold:true,color:K.green});
 const a=['Ridge entraîné sur les données labo','Alignement par normalisation EEG','Calibration avec les premières fenêtres','MLP sur une seconde variante de caractéristiques']; a.forEach((v,i)=>txt(s,`scope-done-${i}`,`•  ${v}`,112,321+i*43,450,34,{size:17,color:K.ink,valign:'middle'}));
 card(s,'scope-not',678,197,520,337,{fill:K.redL,stroke:'#F0CCCC'});pill(s,'NON REPRODUIT',706,219,168,{fill:K.white,color:K.red});txt(s,'scope-not-title','Le modèle de l’article',706,267,420,38,{size:23,bold:true,color:K.red});
 const b=['CS2DA complet','GRL, MK-MMD et CMMD','Toutes les règles de fusion publiées']; b.forEach((v,i)=>txt(s,`scope-not-${i}`,`•  ${v}`,708,321+i*53,450,36,{size:18,color:K.ink,valign:'middle'}));
 txt(s,'scope-bottom','Il s’agit donc d’une reproduction partielle, pas d’une réplication exacte.',132,580,1016,34,{size:17,bold:true,color:K.muted,align:'center',valign:'middle'});
}

// 7. Data pipeline
{
 const s=ppt.slides.add();
 base(s,7,'Nos données','Comment nous préparons les signaux','Le même découpage EEG–PERCLOS est appliqué aux sujets labo et réels.', 'Sources : README.md ; src/extract_all.py',`Préparation des données décrite dans ${project}/README.md et ${project}/src/extract_all.py.`);
 const labels=[['20','lab'],['14','réels'],['24 s','retirées au début'],['8 s','par fenêtre'],['90','caractéristiques']];
 for(let i=0;i<labels.length;i++){const x=58+i*235;card(s,`data-${i}`,x,217,210,157,{fill:K.white});txt(s,`data-v-${i}`,labels[i][0],x+14,235,182,54,{size:30,bold:true,color:[K.blue,K.teal,K.amber,K.blue,K.teal][i],align:'center',valign:'middle'});txt(s,`data-l-${i}`,labels[i][1],x+14,300,182,42,{size:16,bold:true,color:K.muted,align:'center',valign:'middle'});}
 card(s,'data-detail',125,432,1030,129,{fill:K.blueL,stroke:'#C8D9EE'});txt(s,'data-detail-title','Chaque fenêtre EEG devient une ligne de données',153,451,910,31,{size:20,bold:true,color:K.blue});txt(s,'data-detail-copy','18 canaux × 5 bandes de fréquence = 90 valeurs DE, associées à la mesure PERCLOS.',153,494,910,42,{size:19,color:K.ink,valign:'middle'});
}

// 8. Feature choices
{
 const s=ppt.slides.add();
 base(s,8,'Nos choix','Deux façons de résumer l’EEG','Les résultats MLP et Ridge proviennent de deux pipelines de caractéristiques.', 'Sources : src/extract_all.py ; src/extract_all_psd.py',`Détails : ${project}/src/extract_all.py et ${project}/src/extract_all_psd.py.`);
 card(s,'feat-ridge',82,206,520,302,{fill:K.white});pill(s,'UTILISÉ POUR RIDGE',108,228,190,{fill:K.blueL,color:K.blue});txt(s,'feat-ridge-title','Variance par bande',108,280,420,34,{size:22,bold:true,color:K.blue});txt(s,'feat-ridge-body','On filtre le signal dans 5 bandes, calcule sa variance et la transforme en DE.',108,329,425,88,{size:19,color:K.ink,valign:'middle'});txt(s,'feat-ridge-note','18 canaux × 5 bandes = 90 valeurs',108,439,425,30,{size:16,bold:true,color:K.muted,valign:'middle'});
 card(s,'feat-mlp',678,206,520,302,{fill:K.white});pill(s,'UTILISÉ POUR MLP / PSD',704,228,220,{fill:K.tealL,color:K.teal});txt(s,'feat-mlp-title','Puissance spectrale',704,280,420,34,{size:22,bold:true,color:K.teal});txt(s,'feat-mlp-body','On calcule une PSD avec fenêtre de Hann, intègre la puissance dans les bandes et en déduit la DE.',704,329,425,88,{size:19,color:K.ink,valign:'middle'});txt(s,'feat-mlp-note','Même nombre de valeurs : 90',704,439,425,30,{size:16,bold:true,color:K.muted,valign:'middle'});
 txt(s,'feat-caveat','La route PSD se rapproche de la description de l’article, sans être garantie identique.',112,554,1056,32,{size:16,bold:true,color:K.muted,align:'center',valign:'middle'});
}

// 9. Models
{
 const s=ppt.slides.add();
 base(s,9,'Nos modèles','Architecture des modèles testés','Même objectif de prédiction, mais deux modèles aux comportements différents.', 'Sources : src/baseline.py ; src/mlp_comparison.py',`Choix modèles : ${project}/src/baseline.py et ${project}/src/mlp_comparison.py.`);
 card(s,'model-ridge',82,205,520,310,{fill:K.blueL,stroke:'#C8D9EE'});pill(s,'MODÈLE 1',108,228,110,{fill:K.white,color:K.blue});txt(s,'ridge-name','Ridge',108,279,420,42,{size:28,bold:true,color:K.blue});txt(s,'ridge-architecture','90 valeurs EEG\n→ régression linéaire régularisée\n→ valeur PERCLOS',108,338,420,122,{size:20,color:K.ink,valign:'middle'});txt(s,'ridge-param','α = 1',108,471,300,24,{size:16,bold:true,color:K.muted});
 card(s,'model-mlp',678,205,520,310,{fill:K.tealL,stroke:'#BDE7E0'});pill(s,'MODÈLE 2',704,228,110,{fill:K.white,color:K.teal});txt(s,'mlp-name','Réseau MLP',704,279,420,42,{size:28,bold:true,color:K.teal});txt(s,'mlp-architecture','90 valeurs EEG\n→ couches 64 puis 32 neurones\n→ valeur PERCLOS',704,338,420,122,{size:20,color:K.ink,valign:'middle'});txt(s,'mlp-param','α = 0,001 • maximum 300 itérations',704,471,450,24,{size:15,bold:true,color:K.muted});
 txt(s,'models-note','Le MLP est testé sur les caractéristiques PSD ; le Ridge principal utilise la variance.',115,555,1050,33,{size:15,bold:true,color:K.muted,align:'center',valign:'middle'});
}

// 10. protocols and metrics
{
 const s=ppt.slides.add();
 base(s,10,'Évaluation','Comment nous avons évalué les prédictions','Chaque méthode est testée sur les sujets real, un par un.', 'Sources : src/baseline.py ; src/check_calibration.py ; src/extension_calibration.py',`Protocoles et métriques : ${project}/src/baseline.py, ${project}/src/check_calibration.py et ${project}/src/extension_calibration.py.`);
 card(s,'eval-left',82,197,520,340,{fill:K.white});txt(s,'eval-metrics-title','Deux métriques',108,220,420,34,{size:22,bold:true});
 pill(s,'RMSE ↓',108,273,120,{fill:K.blueL,color:K.blue});txt(s,'eval-rmse','Erreur moyenne : plus bas = mieux',108,314,430,45,{size:18,color:K.ink,valign:'middle'});
 pill(s,'PCC ↑',108,388,110,{fill:K.tealL,color:K.teal});txt(s,'eval-pcc','Corrélation prédiction–mesure : plus haut = mieux',108,429,430,64,{size:18,color:K.ink,valign:'middle'});
 card(s,'eval-right',678,197,520,340,{fill:K.white});txt(s,'eval-protocol-title','Trois protocoles',704,220,420,34,{size:22,bold:true});
 const p=['Sans adaptation : apprentissage lab seulement','Alignement : statistiques EEG real','Calibration : début 20 %, test sur les 80 % restants'];p.forEach((v,i)=>txt(s,`eval-proto-${i}`,`•  ${v}`,704,278+i*68,440,52,{size:17,color:K.ink,valign:'middle'}));
 txt(s,'eval-mean-note','Les valeurs présentées sont des moyennes par sujet sur 14 sujets réels.',126,574,1028,31,{size:16,bold:true,color:K.muted,align:'center',valign:'middle'});
}

// 11. Ridge alignment
{
 const s=ppt.slides.add();
 base(s,11,'Résultats Ridge','L’alignement Ridge améliore un peu les moyennes','Ici, les statistiques EEG de toute la série real sont utilisées pour l’alignement.', 'Sources : results/baseline_sans_adaptation.csv ; results/baseline_alignement.csv',`Moyennes et écarts-types calculés sur 14 sujets : ${project}/results/baseline_sans_adaptation.csv et ${project}/results/baseline_alignement.csv. L’alignement utilise les statistiques de toute la série EEG real, sans labels PERCLOS.`);
 resultPanel(s,'ridge-base',82,207,520,284,'Sans adaptation','0,183 ± 0,075','0,235 ± 0,275',K.blue,'Baseline apprise sur les données laboratoire');
 resultPanel(s,'ridge-align',678,207,520,284,'Avec alignement','0,175 ± 0,079','0,251 ± 0,260',K.teal,'Gain moyen faible ; dispersion entre sujets élevée');
 card(s,'ridge-callout',174,530,932,62,{fill:K.greenL,stroke:'#C8E8D5',radius:14});txt(s,'ridge-callout-text','Le Ridge aligné est légèrement meilleur sur les deux moyennes.',198,542,884,36,{size:18,bold:true,color:K.green,align:'center',valign:'middle'});
}

// 12. Ridge calibration
{
 const s=ppt.slides.add();
 base(s,12,'Résultats Ridge','Calibration Ridge sur les 20 % du début','Dans les deux essais, les 80 % suivants servent au test.', 'Sources : results/calibration_check.csv ; results/extension_calibration.csv',`Résultats : ${project}/results/calibration_check.csv et ${project}/results/extension_calibration.csv. Les deux CSV évaluent sur les 80 % de fin.`);
 const headers=[['Méthode',100,365],['RMSE ↓',540,180],['PCC ↑',770,180],['Labels utilisés',980,215]];
 headers.forEach(([v,x,w],i)=>txt(s,`ridge-cal-head-${i}`,v,x,202,w,28,{size:14,bold:true,color:K.muted,align:i===0?'left':'center',valign:'middle'}));
 const rows=[
  ['Référence labo','0,188','0,209','aucun'],
  ['Début 20 % non labellisé','0,183','0,184','EEG seulement'],
  ['Début 20 % labellisé','0,185','0,228','EEG + PERCLOS'],
 ];
 rows.forEach((r,i)=>{const y=245+i*73;card(s,`ridge-cal-card-${i}`,82,y,1116,59,{fill:i===2?K.tealL:K.white,stroke:i===2?'#BDE7E0':K.line,radius:12});txt(s,`ridge-cal-row-${i}-method`,r[0],100,y+10,400,38,{size:17,bold:i===0,color:K.ink,valign:'middle'});txt(s,`ridge-cal-row-${i}-rmse`,r[1],535,y+10,180,38,{size:20,bold:true,color:K.blue,align:'center',valign:'middle'});txt(s,`ridge-cal-row-${i}-pcc`,r[2],765,y+10,180,38,{size:20,bold:true,color:K.teal,align:'center',valign:'middle'});txt(s,`ridge-cal-row-${i}-labels`,r[3],974,y+10,214,38,{size:15,color:K.muted,align:'center',valign:'middle'});});
 card(s,'ridge-cal-takeaway',136,498,1008,88,{fill:K.amberL,stroke:'#F0D8AB',radius:14});txt(s,'ridge-cal-takeaway-text','Sans labels : RMSE baisse, PCC baisse aussi.\nAvec labels : petite hausse du PCC et légère baisse du RMSE.',160,512,960,60,{size:17,bold:true,color:K.ink,align:'center',valign:'middle'});
}

// 13. MLP alignment and unsupervised calibration
{
 const s=ppt.slides.add();
 base(s,13,'Résultats MLP','Le MLP profite de l’alignement, mais le PCC reste faible','Ces essais utilisent la route PSD et le réseau 64–32.', 'Sources : results/mlp_psd_comparison.csv ; results/mlp_psd_check_calibration.csv',`Résultats MLP sur 14 sujets : ${project}/results/mlp_psd_comparison.csv et ${project}/results/mlp_psd_check_calibration.csv. Caractéristiques PSD.`);
 card(s,'mlp-full-row',82,197,1116,170,{fill:K.white});pill(s,'EEG REAL COMPLET',105,214,178,{fill:K.blueL,color:K.blue,size:9});txt(s,'mlp-full-label','MLP avec alignement',105,258,280,32,{size:19,bold:true,color:K.ink});txt(s,'mlp-full-base','Sans : RMSE 0,378  •  PCC 0,049',425,228,700,34,{size:19,color:K.blue,valign:'middle'});txt(s,'mlp-full-align','Aligné : RMSE 0,217  •  PCC 0,142',425,282,700,34,{size:19,bold:true,color:K.teal,valign:'middle'});
 card(s,'mlp-20-row',82,393,1116,170,{fill:K.white});pill(s,'20 % EEG SANS LABEL',105,410,202,{fill:K.amberL,color:K.amber,size:9});txt(s,'mlp-20-label','Calibration non supervisée',105,454,280,32,{size:19,bold:true,color:K.ink});txt(s,'mlp-20-base','Sans : RMSE 0,386  •  PCC 0,029',425,424,700,34,{size:19,color:K.blue,valign:'middle'});txt(s,'mlp-20-align','Aligné : RMSE 0,276  •  PCC −0,014',425,478,700,34,{size:19,bold:true,color:K.amber,valign:'middle'});
 txt(s,'mlp-align-bottom','Le RMSE baisse dans les deux essais ; avec 20 % EEG, le PCC ne progresse pas.',126,590,1028,30,{size:16,bold:true,color:K.muted,align:'center',valign:'middle'});
}

// 14. MLP supervised calibration
{
 const s=ppt.slides.add();
 base(s,14,'Résultats MLP','Avec les premiers labels, le MLP réduit fortement le RMSE','On entraîne avec le début labellisé, puis on teste sur les 80 % restants.', 'Source : results/mlp_psd_extension_calibration.csv',`Résultats : ${project}/results/mlp_psd_extension_calibration.csv; méthode : ${project}/src/mlp_extension_calibration.py. Moyennes sur 14 sujets.`);
 resultPanel(s,'mlp-cal-base',82,207,520,284,'Sans calibration','0,386 ± 0,160','0,029 ± 0,264',K.blue,'Test sur les 80 % de fin');
 resultPanel(s,'mlp-cal-labeled',678,207,520,284,'Avec 20 % labellisés','0,214 ± 0,110','0,151 ± 0,258',K.teal,'Le modèle reçoit les PERCLOS du début');
 card(s,'mlp-cal-callout',174,530,932,62,{fill:K.tealL,stroke:'#BDE7E0',radius:14});txt(s,'mlp-cal-callout-text','Gain net dans cet essai, mais il dépend de labels disponibles pour chaque personne.',198,542,884,36,{size:18,bold:true,color:K.teal,align:'center',valign:'middle'});
}

// 15. Article comparison
{
 const s=ppt.slides.add();
 base(s,15,'Comparaison','Nos scores sont-ils meilleurs que ceux de l’article ?','CS2DA Max a les meilleures valeurs publiées parmi les repères affichés.', 'Source : R6_Luo2024.pdf, tableaux 5–6 ; CSV du projet',`Article : ${paper}, tableaux 5–6, p. 16. Projet : ${project}/results/baseline_alignement.csv et ${project}/results/extension_calibration.csv. Comparaison non directe : modèles et protocoles différents.`);
 const rows=[
  ['Article • SVR sans adaptation','0,211','0,524',K.blueL,K.blue],
  ['Article • CS2DA Max','0,137','0,664',K.blueL,K.blue],
  ['Notre Ridge aligné','0,175','0,251',K.tealL,K.teal],
 ];
 txt(s,'compare-head-method','Méthode',100,205,500,28,{size:14,bold:true,color:K.muted,valign:'middle'});txt(s,'compare-head-rmse','RMSE ↓',675,205,170,28,{size:14,bold:true,color:K.muted,align:'center',valign:'middle'});txt(s,'compare-head-pcc','PCC ↑',915,205,170,28,{size:14,bold:true,color:K.muted,align:'center',valign:'middle'});
 rows.forEach((r,i)=>{const y=246+i*68;card(s,`cmp-card-${i}`,82,y,1116,56,{fill:r[3],stroke:r[3]===K.tealL?'#BDE7E0':'#C8D9EE',radius:12});txt(s,`cmp-method-${i}`,r[0],102,y+8,515,40,{size:18,bold:true,color:r[4],valign:'middle'});txt(s,`cmp-rmse-${i}`,r[1],675,y+8,170,40,{size:20,bold:true,color:K.ink,align:'center',valign:'middle'});txt(s,`cmp-pcc-${i}`,r[2],915,y+8,170,40,{size:20,bold:true,color:K.ink,align:'center',valign:'middle'});});
 card(s,'compare-caveat',122,475,1036,110,{fill:K.redL,stroke:'#F0CCCC',radius:14});txt(s,'compare-caveat-title','Réponse courte',148,489,240,26,{size:15,bold:true,color:K.red});txt(s,'compare-caveat-text','Non, nos résultats ne dépassent pas CS2DA Max sur les valeurs publiées.\nMais la comparaison reste indicative : nos modèles et découpages diffèrent.',148,522,972,50,{size:17,bold:true,color:K.ink,valign:'middle'});
}

// 16. Conclusion
{
 const s=ppt.slides.add();
 base(s,16,'Conclusion','Conclusion : ce qu’on peut affirmer','Notre projet donne une première réponse, avec des gains modestes et des limites claires.', 'Sources : résultats projet ; reports/Carte1.md ; article Luo et al. (2024)',`Conclusion fondée sur ${project}/results/*.csv, ${project}/reports/Carte1.md et ${paper}.`);
 const takeaways=[
  ['1','L’alignement simple améliore légèrement le Ridge.'],
  ['2','Les premiers labels peuvent aider, surtout le MLP, mais doivent être disponibles.'],
  ['3','Le PCC moyen reste faible et varie beaucoup selon les personnes.'],
 ];
 takeaways.forEach((r,i)=>{const y=192+i*82;card(s,`end-card-${i}`,92,y,1096,64,{fill:K.white});rect(s,`end-dot-${i}`,112,y+14,36,36,i===1?K.amber:K.teal,{geometry:'ellipse'});txt(s,`end-n-${i}`,r[0],112,y+15,36,34,{size:15,bold:true,color:K.white,align:'center',valign:'middle'});txt(s,`end-text-${i}`,r[1],170,y+10,980,44,{size:19,bold:i===0,color:K.ink,valign:'middle'});});
 card(s,'end-banner',126,466,1028,123,{fill:K.navy,stroke:K.navy,radius:18});txt(s,'end-answer','Nous n’avons pas reproduit CS2DA.\nL’article conserve les meilleurs scores publiés ; le gain Ridge est modeste.',158,484,965,82,{size:20,bold:true,color:K.white,align:'center',valign:'middle'});
}

await fs.mkdir(renderDir,{recursive:true});
for(let i=0;i<ppt.slides.items.length;i++){const blob=await ppt.export({slide:ppt.slides.items[i],format:'png',scale:1});await fs.writeFile(path.join(renderDir,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await blob.arrayBuffer()));}
const pptx=await PresentationFile.exportPptx(ppt);await pptx.save(candidate);
console.log(JSON.stringify({candidate,slideCount:ppt.slides.items.length,font},null,2));
