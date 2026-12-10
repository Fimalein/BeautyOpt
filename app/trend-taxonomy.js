"use strict";
const TrendTaxonomy=(()=>{
 const axes=[
  {
    "id": "hair.length",
    "ja": "髪の長さ",
    "ko": "머리 길이",
    "values": [
      "short",
      "medium",
      "long"
    ],
    "layer": "hair",
    "control": "length",
    "mapping": "proxy"
  },
  {
    "id": "hair.bang_density",
    "ja": "前髪の厚み",
    "ko": "앞머리 숱",
    "values": [
      "none",
      "light",
      "medium",
      "heavy"
    ],
    "layer": "hair",
    "control": "bangDensity",
    "mapping": "proxy"
  },
  {
    "id": "hair.part",
    "ja": "分け目",
    "ko": "가르마",
    "values": [
      "center",
      "off_center",
      "side",
      "hidden"
    ],
    "layer": "hair",
    "control": "part",
    "mapping": "proxy"
  },
  {
    "id": "hair.layers",
    "ja": "レイヤー",
    "ko": "레이어",
    "values": [
      "low",
      "medium",
      "high"
    ],
    "layer": "hair",
    "control": "layers",
    "mapping": "proxy"
  },
  {
    "id": "hair.wave",
    "ja": "ウェーブ",
    "ko": "웨이브",
    "values": [
      "straight",
      "loose",
      "strong"
    ],
    "layer": "hair",
    "control": "wave",
    "mapping": "proxy"
  },
  {
    "id": "hair.side_volume",
    "ja": "横のボリューム",
    "ko": "옆 볼륨",
    "values": [
      "low",
      "medium",
      "high"
    ],
    "layer": "hair",
    "control": "sideVolume",
    "mapping": "proxy"
  },
  {
    "id": "eye.liner_width",
    "ja": "アイラインの太さ",
    "ko": "아이라인 두께",
    "values": [
      "none",
      "thin",
      "medium",
      "thick"
    ],
    "layer": "makeup",
    "control": "linerWidth",
    "mapping": "proxy"
  },
  {
    "id": "eye.liner_angle",
    "ja": "アイラインの向き",
    "ko": "아이라인 방향",
    "values": [
      "down",
      "level",
      "up"
    ],
    "layer": "makeup",
    "control": "linerAngle",
    "mapping": "proxy"
  },
  {
    "id": "eye.lash_emphasis",
    "ja": "まつ毛の強調",
    "ko": "속눈썹 강조",
    "values": [
      "low",
      "medium",
      "high"
    ],
    "layer": "makeup",
    "control": "lashLength",
    "mapping": "partial"
  },
  {
    "id": "eye.shadow_intensity",
    "ja": "アイシャドウの濃さ",
    "ko": "아이섀도 강도",
    "values": [
      "low",
      "medium",
      "high"
    ],
    "layer": "makeup",
    "control": "shadowOpacity",
    "mapping": "partial"
  },
  {
    "id": "lip.gloss",
    "ja": "リップのツヤ",
    "ko": "립 광택",
    "values": [
      "matte",
      "satin",
      "glossy"
    ],
    "layer": "makeup",
    "control": "lipGloss",
    "mapping": "proxy"
  },
  {
    "id": "lip.gradient",
    "ja": "リップのグラデーション",
    "ko": "립 그라데이션",
    "values": [
      "uniform",
      "gradient"
    ],
    "layer": null,
    "control": null,
    "mapping": "unsupported"
  },
  {
    "id": "lip.color_family",
    "ja": "リップの色系統",
    "ko": "립 색상 계열",
    "values": [
      "red",
      "pink",
      "coral",
      "brown",
      "berry",
      "neutral",
      "other"
    ],
    "layer": "makeup",
    "control": "lip",
    "mapping": "partial"
  },
  {
    "id": "cheek.placement",
    "ja": "チーク位置",
    "ko": "블러셔 위치",
    "values": [
      "central",
      "high",
      "outer",
      "other"
    ],
    "layer": "makeup",
    "control": "blushX",
    "mapping": "partial"
  },
  {
    "id": "base.finish",
    "ja": "ベースの質感",
    "ko": "피부 표현",
    "values": [
      "matte",
      "semi_matte",
      "dewy"
    ],
    "layer": null,
    "control": null,
    "mapping": "unsupported"
  },
  {
    "id": "brow.shape",
    "ja": "眉の形",
    "ko": "눈썹 모양",
    "values": [
      "straight",
      "soft_arch",
      "arched"
    ],
    "layer": null,
    "control": null,
    "mapping": "unsupported"
  },
  {
    "id": "brow.thickness",
    "ja": "眉の太さ",
    "ko": "눈썹 두께",
    "values": [
      "thin",
      "medium",
      "thick"
    ],
    "layer": null,
    "control": null,
    "mapping": "unsupported"
  },
  {
    "id": "hair.color_family",
    "ja": "髪色の系統",
    "ko": "머리 색상 계열",
    "values": [
      "black",
      "brown",
      "blonde",
      "red",
      "other"
    ],
    "layer": "hair",
    "control": "color",
    "mapping": "partial"
  }
];
 const sources=[
  {
    "id": "JP01",
    "name": "資生堂 ビューティートレンド研究",
    "region": "JP",
    "channel": "editorial",
    "metric": "qualitative",
    "url": "https://corp.shiseido.com/jp/news/detail.html?n=00000000003753",
    "use": "季節別の専門家予測・属性の発見",
    "limit": "提案と実際の採用率は別。画像・本文の転載条件は未確認。",
    "review": "metadata_only"
  },
  {
    "id": "JP02",
    "name": "ホットペッパービューティーアカデミー 美容センサス",
    "region": "JP",
    "channel": "survey",
    "metric": "reported_survey",
    "url": "https://hba.beauty.hotpepper.jp/search/search_cat/census/",
    "use": "サロン利用・美容意識・購買行動",
    "limit": "質問・分母・調査期間の一致が必要。出典明記、掲載情報の改変禁止。派生集計の許可は未確認。",
    "review": "metadata_only"
  },
  {
    "id": "JP03",
    "name": "@cosme クチコミ・ランキング",
    "region": "JP",
    "channel": "review",
    "metric": "rank",
    "url": "https://www.cosme.net/html/sng/review/",
    "use": "商品レビュー由来の順位",
    "limit": "独自集計で採用率ではない。データ利用契約は別途確認。",
    "review": "metadata_only"
  },
  {
    "id": "JP04",
    "name": "ZOZO RESEARCH Data Release",
    "region": "JP",
    "channel": "research_dataset",
    "metric": "dataset",
    "url": "https://research.zozo.com/data.html",
    "use": "服装推薦・属性抽出の研究候補",
    "limit": "データセットごとの対象、時点、利用資格、契約を確認。美容流行系列ではない。",
    "review": "metadata_only"
  },
  {
    "id": "KR01",
    "name": "NAVER DataLab",
    "region": "KR",
    "channel": "search",
    "metric": "relative_index",
    "url": "https://developers.naver.com/docs/serviceapi/datalab/search/search.md",
    "use": "韓国の検索関心・年齢等の条件別",
    "limit": "最大値100の相対指数。API登録・条件確認が必要。異なる取得範囲の数値は直接比較しない。",
    "review": "metadata_only"
  },
  {
    "id": "KR02",
    "name": "Opensurvey Beauty Trend Report",
    "region": "KR",
    "channel": "survey",
    "metric": "reported_survey",
    "url": "https://blog.opensurvey.co.kr/trendreport/beauty-2026/",
    "use": "韓国の色物・メイク・購買調査",
    "limit": "年次・対象・質問を確認。生データの利用許諾は未確認。",
    "review": "metadata_only"
  },
  {
    "id": "KR03",
    "name": "Glowpick Awards",
    "region": "KR",
    "channel": "review",
    "metric": "rank",
    "url": "https://www.glowpick.com/awards",
    "use": "レビュー・商品評価",
    "limit": "順位は採用率でない。自動収集・再配布許可未確認。",
    "review": "metadata_only"
  },
  {
    "id": "KR04",
    "name": "AI-Hub 韓国人ヘアスタイル画像データ",
    "region": "KR",
    "channel": "research_dataset",
    "metric": "dataset",
    "url": "https://aihub.or.kr/aihubdata/data/view.do?dataSetSn=85",
    "use": "髪型認識のラベル設計候補",
    "limit": "公式ページに国内者のみ申請可と記載。取得せず、時系列の代表性も未確認。",
    "review": "metadata_only"
  },
  {
    "id": "GL01",
    "name": "Google Trends",
    "region": "GLOBAL",
    "channel": "search",
    "metric": "relative_index",
    "url": "https://support.google.com/trends/answer/4365533?hl=ja",
    "use": "日本・韓国の検索関心",
    "limit": "0–100の正規化指標、絶対検索数・採用率ではない。別窓の連結は未検証。",
    "review": "metadata_only"
  },
  {
    "id": "JP05",
    "name": "Opensurvey 日本美容トレンドレポート",
    "region": "JP",
    "channel": "survey",
    "metric": "reported_survey",
    "url": "https://opensurvey.io/ja/resources/featured/beauty-2026/",
    "use": "日本の美容意識・購買",
    "limit": "調査対象・質問の異なる国間比較に注意。元データ利用条件未確認。",
    "review": "metadata_only"
  }
];
 const exact=(x,keys)=>x&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
 function validateStyle(x){
   if(!exact(x,["schemaVersion","attributes"])||x.schemaVersion!==1||!x.attributes||typeof x.attributes!=="object"||Array.isArray(x.attributes))throw Error("Invalid style descriptor");
   const entries=Object.entries(x.attributes);
   if(!entries.length||entries.length>axes.length)throw Error("Invalid attribute count");
   for(const [key,v] of entries){const a=axes.find(a=>a.id===key);if(!a||!a.values.includes(v))throw Error("Invalid attribute "+key);}
   return {schemaVersion:1,attributes:Object.fromEntries(entries.sort(([a],[b])=>a.localeCompare(b)))};
 }
 // Missing attributes mean unknown. None is a specific observed category, never missing.
 function matches(observed,style){
   const o=validateStyle(observed).attributes,s=validateStyle(style).attributes;
   let unknown=false;for(const [k,v] of Object.entries(s)){if(!Object.hasOwn(o,k))unknown=true;else if(o[k]!==v)return "no";}
   return unknown?"unknown":"yes";
 }
 function sourceGate(id,metric){
   const s=sources.find(s=>s.id===id);if(!s)throw Error("Unknown source");
   if(metric==="sample_share")return {allowed:false,reason:"No registered source has verified compatible numerator, denominator, sampling design and reuse rights"};
   if(metric!==s.metric) return {allowed:false,reason:"Metric mismatch"};
   return {allowed:false,reason:"Metadata only; obtain and review rights and data contract before ingestion"};
 }
 function freeze(x){if(x&&typeof x==="object"){Object.values(x).forEach(freeze);Object.freeze(x);}return x;}
 return Object.freeze({axes:freeze(axes),sources:freeze(sources),validateStyle,matches,sourceGate});
})();
if(typeof module!=="undefined")module.exports=TrendTaxonomy;
