export const STYLES = `
:host{display:block;--line:var(--divider-color,#333);--panel:var(--card-background-color,#1c1c1c);--ink:var(--primary-text-color,#e6e6e6);--dim:var(--secondary-text-color,#9b9b9b)}
main{max-width:1180px;margin:0 auto;padding:12px;container-type:inline-size;color:var(--ink);font-size:15px;line-height:1.4}
.hero{border-radius:16px;overflow:hidden;color:#fff}
.top{display:flex;align-items:flex-end}.words{padding:22px 26px;align-self:flex-start;flex:1;min-width:0}
.when{font-size:14px;font-weight:600;opacity:.9;margin-bottom:2px}
.words h1{font-size:18px;margin:0;font-weight:600}.big{font-size:58px;font-weight:700;line-height:1.15}.words p{margin:4px 0;font-weight:500}
.pic{width:62%;max-width:680px}.pic svg{display:block;width:100%;overflow:visible}
.flow{animation:flow 1s linear infinite}.flow.back{animation-direction:reverse}@keyframes flow{to{stroke-dashoffset:-18}}
@media(prefers-reduced-motion:reduce){.flow{animation:none}}
.strip{position:relative;display:flex;flex-wrap:wrap;gap:12px 36px;align-items:center;background:#08101fe0;padding:12px 26px}
.strip span{display:block;font-size:13px;color:#aab6ca}.strip b{font-size:21px}.strip .good{color:#7fe0a0}
.replay{flex:1 1 280px;display:flex;gap:12px;align-items:center}.replay input{flex:1;accent-color:#fff;min-width:0;height:32px}
.replay button{background:none;border:0;color:#fff;font-size:18px;min-width:44px;min-height:44px;cursor:pointer}.replay em{font-style:normal;min-width:44px}
nav{display:flex;gap:8px;margin:14px 0;flex-wrap:wrap}
nav button{flex:1;min-height:64px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;min-width:0;border:1px solid var(--line);border-radius:12px;background:var(--panel);color:var(--ink);font:600 14px inherit;font-family:inherit;cursor:pointer;padding:0 8px}
nav button[aria-current]{background:var(--ink);color:var(--primary-background-color,#111)}
nav button.small{flex:0 0 auto;min-width:76px}
.icon{width:30px;height:30px}
.need{display:flex;gap:12px;align-items:center;justify-content:space-between;border:1px solid #e79a4a;border-radius:14px;padding:12px 18px;margin-bottom:12px;background:var(--panel)}
.need p{margin:2px 0}.need button{flex:none}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
section{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:20px 22px;display:flex;flex-direction:column;min-width:0}
section.wide{grid-column:1/-1}
h2{margin:0 0 12px;font-size:19px;font-weight:600}.lead{margin:0 0 12px;font-size:17px}.quiet{color:var(--dim);margin:8px 0 0}
.row{display:flex;justify-content:space-between;gap:12px;padding:6px 0}.row b{text-align:right}.good{color:#4cc87a}
.more{margin-top:auto;border:1px solid var(--line);border-radius:12px;padding:0 16px;min-height:48px;font:600 15px inherit;font-family:inherit;display:flex;justify-content:space-between;align-items:center;background:none;color:var(--ink);cursor:pointer}
.row+.more,.legend+.more,p+.more{margin-top:12px}
.bar{height:18px;border-radius:9px;background:#8883;display:flex;overflow:hidden;margin-top:6px}.bar.thin{height:8px;margin-bottom:8px}.bar i{display:block;height:100%}
.figures{display:flex;justify-content:space-between;gap:10px;margin-bottom:8px;flex-wrap:wrap}.figures span{display:block;font-size:13px;color:var(--dim)}.figures b{font-size:21px}
.chart{display:block;width:100%;height:auto;overflow:visible}.gl{stroke:var(--line)}.ax0{stroke:var(--dim)}.ax{fill:var(--dim);font-size:12px}.lb{fill:var(--ink);font-size:13px;font-weight:700}
.legend{display:flex;flex-wrap:wrap;gap:14px;font-size:13px;color:var(--dim);margin:4px 0 8px}.legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px}
.tip{position:fixed;z-index:10;pointer-events:none;background:#000e;color:#fff;border-radius:8px;padding:6px 10px;font-size:13px;max-width:260px;white-space:pre-line}
.hit{fill:transparent;cursor:crosshair}.hit:hover{fill:#8884}
dialog{box-sizing:border-box;width:min(700px,calc(100vw - 16px));max-height:calc(100dvh - 32px);margin:auto;padding:0;border:1px solid var(--line);border-radius:18px;background:var(--primary-background-color,#111);color:var(--ink);font-size:15px;line-height:1.4;overflow:auto;overscroll-behavior:contain}dialog::backdrop{background:#000a}
.sheet{padding:0 12px 12px;container-type:inline-size}.close{position:sticky;top:8px;float:right;z-index:1;width:44px;height:44px;margin:8px 0;border:1px solid var(--line);border-radius:50%;background:var(--panel);color:var(--ink);font-size:20px;cursor:pointer}.sheet .grid{clear:both}
table{width:100%;border-collapse:collapse;font-size:14px}td{padding:6px 2px;border-bottom:1px solid var(--line)}.md th{padding:6px 2px;border-bottom:1px solid var(--line);text-align:left}.md .num{text-align:right;white-space:nowrap}img{max-width:100%}details summary{cursor:pointer;min-height:44px;display:flex;align-items:center}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px}.chip{flex:none;min-height:44px;min-width:72px;border:1px solid var(--line);border-radius:12px;background:none;color:var(--ink);font:600 14px inherit;font-family:inherit;cursor:pointer;padding:0 14px}.chip[aria-pressed="true"]{background:var(--ink);color:var(--primary-background-color,#111)}
.row small{display:block;font-size:13px;color:var(--dim)}
.settings{columns:2 340px;column-gap:14px}.settings section{break-inside:avoid;margin-bottom:14px}
.set{display:flex;align-items:center;justify-content:space-between;gap:14px;min-height:56px;padding:8px 0;border-top:1px solid var(--line)}h2+.set{border-top:0}
.set b{display:block;font-weight:600}.set span{display:block;font-size:13px;color:var(--dim)}
.switch{flex:none;width:52px;height:32px;border-radius:16px;border:0;background:#8886;position:relative;cursor:pointer}.switch::after{content:"";position:absolute;top:4px;left:4px;width:24px;height:24px;border-radius:50%;background:#fff;transition:left .15s}
.switch[aria-checked="true"]{background:#2e9e5b}.switch[aria-checked="true"]::after{left:24px}
.stepper{flex:none;display:flex;align-items:center;border:1px solid var(--line);border-radius:12px}.stepper button{width:44px;height:44px;border:0;background:none;color:var(--ink);font-size:22px;cursor:pointer}.stepper b{min-width:64px;text-align:center}
.set input[type=time]{flex:none;min-height:44px;border:1px solid var(--line);border-radius:12px;background:none;color:var(--ink);font:600 15px inherit;font-family:inherit;padding:0 10px;color-scheme:light dark}
:is(.switch,.stepper button,.set input):disabled{opacity:.4;cursor:default}
h3{margin:16px 0 6px;font-size:15px;font-weight:600}
.total{margin:8px 0 0}.total b{font-size:32px}.total span{color:var(--dim)}
.device{display:flex;align-items:center;gap:12px;width:100%;min-height:60px;padding:10px 0 4px;border:0;border-top:1px solid var(--line);background:none;color:var(--ink);font:inherit;text-align:left;cursor:pointer}div.device{cursor:default}
.face{display:grid;place-items:center;flex:none;width:40px;height:40px;border-radius:12px;background:#8882}.who{flex:1;min-width:0}.who b,.sum b{display:block}.who small,.sum small{display:block;font-size:13px;color:var(--dim)}.sum{text-align:right;white-space:nowrap}.chev{flex:none;width:12px;color:var(--dim)}
.opened{background:#8881;border-radius:12px;padding:4px 14px 12px;margin-bottom:10px}
.advice{margin-top:12px;padding:10px 14px;border-radius:12px;background:#e0a10029}.advice.ok{background:#4cc87a24}.advice p{margin:2px 0 0;font-size:14px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:8px}.row em{font-style:normal;color:var(--dim)}
.field{display:flex;flex-direction:column;gap:4px;margin-top:10px;min-width:0}.field>span{font-size:13px;color:var(--dim)}.field :is(select,input){box-sizing:border-box;width:100%;min-height:44px;border:1px solid var(--line);border-radius:12px;background:var(--panel);color:var(--ink);font:500 15px inherit;font-family:inherit;padding:0 10px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:10px}
@container (max-width:700px){.top{display:block}.pic{width:100%}.words{padding:18px 18px 0}.big{font-size:46px}.strip{padding:12px 18px}.grid{grid-template-columns:minmax(0,1fr)}section{padding:18px 16px}.ax{font-size:17px}.lb{font-size:19px}nav{gap:6px}nav button{font-size:12px;padding:0 2px}nav button.small{flex:1;min-width:0}.icon{width:28px;height:28px}table{font-size:13px}}
@container (max-width:340px){nav{gap:4px}nav button{font-size:11px;padding:0}}
`;
