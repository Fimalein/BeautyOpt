"use strict";
// Public knowledge only. No personal profiles, ratings or prescriptions.
const BeautyKnowledge=(()=>{
  const sources=[
  {
    "id": "S01",
    "title": "Measurement of eye size illusion caused by eyeliner, mascara, and eye shadow",
    "year": 2015,
    "url": "https://pubmed.ncbi.nlm.nih.gov/26454904/",
    "scope": "心理物理実験。アイライン・マスカラ・アイシャドウと知覚上の目の大きさ。",
    "limit": "個々の顔や製品、現在のSVGパラメータへの定量的転用は未検証。"
  },
  {
    "id": "S02",
    "title": "A real-life illusion of assimilation in the human face: eye size illusion caused by eyebrows and eye shadow",
    "year": 2015,
    "url": "https://pubmed.ncbi.nlm.nih.gov/25852522/",
    "scope": "眉の位置、アイシャドウ、観察距離を変えた知覚実験。",
    "limit": "眉の位置を変える実験であり、眉メイクだけで同じ変化が得られるとは限らない。"
  },
  {
    "id": "S03",
    "title": "Aspects of facial contrast decrease with age and are cues for age perception",
    "year": 2013,
    "url": "https://pubmed.ncbi.nlm.nih.gov/23483959/",
    "scope": "成人白人女性の顔画像を用いた顔のコントラストと年齢知覚の研究。",
    "limit": "対象集団・照明・刺激条件に依存し、似合う色や個人選好を直接測定していない。"
  },
  {
    "id": "S04",
    "title": "Differential effects of makeup on perceived age",
    "year": 2019,
    "url": "https://doi.org/10.1111/bjop.12337",
    "scope": "メイクによる年齢知覚の変化が元の年齢などに依存することを検討。",
    "limit": "若く見えることを価値とみなさない。本人の年齢や魅力の予測に使用しない。"
  },
  {
    "id": "S05",
    "title": "Facial Contrast Is a Cross-Cultural Cue for Perceiving Age",
    "year": 2017,
    "url": "https://pubmed.ncbi.nlm.nih.gov/28790941/",
    "scope": "複数の集団の顔画像および観察者を用いたコントラストと年齢知覚の研究。",
    "limit": "文化横断的な集団傾向であり、個人に最適なコントラストの処方ではない。"
  }
];
  const entries=[
  {
    "id": "E01",
    "kind": "empirical",
    "domain": "eye",
    "goal": "eye_emphasis",
    "claim": "アイライン・マスカラ・アイシャドウは、条件によって知覚上の目の大きさに影響する。",
    "sources": [
      "S01"
    ],
    "caveat": "効果は単純な加算ではない。大きく見えることと似合うことは別。"
  },
  {
    "id": "E02",
    "kind": "empirical",
    "domain": "eye",
    "goal": "eye_emphasis",
    "claim": "眉と目の距離やアイシャドウが、知覚される目の大きさに関係する。",
    "sources": [
      "S02"
    ],
    "caveat": "骨格の変更を推奨するものではない。"
  },
  {
    "id": "E03",
    "kind": "empirical",
    "domain": "contrast",
    "goal": "contrast_balance",
    "claim": "顔のパーツと周囲の肌の色・明度コントラストは、年齢知覚に関係する視覚的手掛かりの一つ。",
    "sources": [
      "S03",
      "S05"
    ],
    "caveat": "好ましい方向を定める研究ではない。個人への年齢・魅力評価に使用しない。"
  },
  {
    "id": "E04",
    "kind": "empirical",
    "domain": "contrast",
    "goal": "contrast_balance",
    "claim": "メイクによる年齢印象の変化は元の年齢などの条件によって異なる。",
    "sources": [
      "S04"
    ],
    "caveat": "全員に同じ方向の効果を仮定しない。"
  },
  {
    "id": "H01",
    "kind": "hypothesis",
    "domain": "eye",
    "goal": "eye_emphasis",
    "claim": "目元を強調したいとき、アイラインの太さだけを変えた候補を比較する。",
    "sources": [
      "S01"
    ],
    "caveat": "既存研究を参考にした実験案。本人の選好は未知。",
    "trial": {
      "parameter": "linerWidth",
      "values": [
        15,
        35,
        60
      ]
    }
  },
  {
    "id": "H02",
    "kind": "hypothesis",
    "domain": "eye",
    "goal": "eye_emphasis",
    "claim": "目元の存在感を控えたいとき、まつ毛の長さと他のメイクを分離して比較する。",
    "sources": [
      "S01"
    ],
    "caveat": "弱いメイクが常に似合うとは限らない。",
    "trial": {
      "parameter": "lashLength",
      "values": [
        10,
        30,
        60
      ]
    }
  },
  {
    "id": "H03",
    "kind": "hypothesis",
    "domain": "hair",
    "goal": "silhouette_balance",
    "claim": "髪のサイドボリュームが全体のシルエットに与える印象を比較する。",
    "sources": [],
    "caveat": "未検証のスタイリング仮説。顔型による固定ルールは設けない。",
    "trial": {
      "parameter": "sideVolume",
      "values": [
        15,
        35,
        65
      ]
    }
  },
  {
    "id": "H04",
    "kind": "hypothesis",
    "domain": "hair",
    "goal": "silhouette_balance",
    "claim": "前髪の厚みを変え、顔の露出と全体の印象を比較する。",
    "sources": [],
    "caveat": "未検証。描画方式の誤差と実際の髪質を考慮する。",
    "trial": {
      "parameter": "bangDensity",
      "values": [
        0,
        35,
        75
      ]
    }
  }
];
  const goals=Object.freeze({eye_emphasis:"目元の存在感",contrast_balance:"色・明度のバランス",silhouette_balance:"髪型とシルエット"});
  function validate(){
    const ids=new Set(),refs=new Set();
    for(const s of sources){if(refs.has(s.id)||!s.url.startsWith("https://")||!s.scope||!s.limit)throw Error("Invalid source");refs.add(s.id);}
    for(const e of entries){
      if(ids.has(e.id)||!["empirical","hypothesis"].includes(e.kind)||!Object.hasOwn(goals,e.goal)||!e.claim||!e.caveat||!Array.isArray(e.sources)||e.sources.some(x=>!refs.has(x)))throw Error("Invalid entry");
      if(e.kind==="empirical"&&(!e.sources.length||e.trial))throw Error("Empirical entry requires evidence and no trial");
      if(e.kind==="hypothesis"&&(!e.trial||!Array.isArray(e.trial.values)||e.trial.values.length<2||e.trial.values.some(v=>!Number.isInteger(v))))throw Error("Invalid trial");
      ids.add(e.id);
    }
    return true;
  }
  function freeze(x){if(x&&typeof x==="object"){Object.values(x).forEach(freeze);Object.freeze(x);}return x;}
  validate();freeze(sources);freeze(entries);
  function list(goal="all",kind="all"){
    return entries.filter(e=>(goal==="all"||e.goal===goal)&&(kind==="all"||e.kind===kind));
  }
  return Object.freeze({sources,entries,goals,list,validate});
})();
if(typeof module!=="undefined")module.exports=BeautyKnowledge;
