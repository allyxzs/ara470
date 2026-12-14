"""Ponte de comando: página única, offline, sem CDN nem fontes externas."""
import math


def _roda_svg() -> str:
    cx = cy = 110
    partes = [f'<svg id="timao" viewBox="0 0 220 220" role="img" aria-label="Timão de madeira">']
    for i in range(8):
        ang = math.radians(i * 45)
        x2, y2 = cx + 102 * math.cos(ang), cy + 102 * math.sin(ang)
        x1, y1 = cx + 62 * math.cos(ang), cy + 62 * math.sin(ang)
        partes.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#7a4a21" stroke-width="9" stroke-linecap="round"/>')
        partes.append(f'<circle cx="{x2:.1f}" cy="{y2:.1f}" r="8" fill="#96602c" stroke="#5d3a17" stroke-width="2"/>')
    partes.append(f'<circle cx="{cx}" cy="{cy}" r="72" fill="none" stroke="#7a4a21" stroke-width="13"/>')
    partes.append(f'<circle cx="{cx}" cy="{cy}" r="72" fill="none" stroke="#96602c" stroke-width="4" stroke-dasharray="3 7"/>')
    for i in range(8):
        ang = math.radians(i * 45 + 22)
        x, y = cx + 30 * math.cos(ang), cy + 30 * math.sin(ang)
        partes.append(f'<line x1="{cx}" y1="{cy}" x2="{x + 34 * math.cos(ang):.1f}" y2="{y + 34 * math.sin(ang):.1f}" stroke="#8a5626" stroke-width="7"/>')
    partes.append(f'<circle cx="{cx}" cy="{cy}" r="21" fill="#b08a3e" stroke="#6e5220" stroke-width="3"/>')
    partes.append(f'<circle cx="{cx}" cy="{cy}" r="7" fill="#5d3a17"/>')
    partes.append("</svg>")
    return "".join(partes)


def pagina() -> str:
    return """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ARA 470 Timão — Cada pod, no seu rumo</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:Georgia,'Times New Roman',serif;color:#2b2118;
 background:repeating-linear-gradient(90deg,#4a3421 0 86px,#543b26 86px 90px,#46301e 90px 176px)}
.ponte{max-width:1180px;margin:0 auto;padding:18px 16px 40px}
.janela{background:linear-gradient(#b9d2dd,#dcebf0 55%,#9fc0cc);border:10px solid #3c2a18;
 border-radius:6px;padding:16px 22px;box-shadow:inset 0 0 0 3px #8a6a3e,0 8px 22px #0008;position:relative}
.janela:before,.janela:after{content:"";position:absolute;top:0;bottom:0;width:14px;background:#3c2a18}
.janela:before{left:33%}.janela:after{right:33%}
h1{margin:0;font-size:34px;letter-spacing:2px;color:#22303d}
h1 small{display:block;font-size:16px;font-style:italic;letter-spacing:0;color:#43586a;margin-top:2px}
.mar{position:absolute;right:26px;bottom:12px;font-family:monospace;font-size:13px;color:#33505f}
.painel{display:grid;grid-template-columns:290px 1fr 250px;gap:18px;margin-top:18px}
@media(max-width:900px){.painel{grid-template-columns:1fr}}
.placa{background:linear-gradient(#6b4a2a,#593d22);border:3px solid #3c2a18;border-radius:8px;
 padding:16px;color:#f3ead8;box-shadow:0 6px 16px #0007;text-align:center}
.placa h2{font-size:15px;letter-spacing:3px;margin:0 0 8px;color:#e8c87a}
#timao{width:220px;height:220px;cursor:pointer;transition:transform .7s cubic-bezier(.3,1.4,.5,1)}
.filtro{display:flex;gap:6px;justify-content:center;flex-wrap:wrap;margin-top:8px}
.filtro button{font-family:Georgia,serif;background:#f3ead8;border:2px solid #3c2a18;border-radius:20px;
 padding:4px 12px;cursor:pointer;font-size:14px}
.filtro button.ativo{background:#a63d2a;color:#fff}
.telegrafo{font-size:44px;line-height:1}
.alavanca{width:10px;height:86px;background:#b08a3e;margin:6px auto;border-radius:5px;transform-origin:bottom center;transition:transform .6s}
.alavanca:before{content:"";display:block;width:30px;height:30px;border-radius:50%;background:#7a2e1d;margin-left:-10px}
.posicoes{display:flex;justify-content:space-between;font-family:monospace;font-size:12px;letter-spacing:1px}
.nota{font-size:46px;color:#e8c87a;margin:4px 0}
.vigias{display:flex;gap:14px;flex-wrap:wrap;margin:0 0 14px}
.vigia{width:104px;height:104px;border-radius:50%;cursor:pointer;border:9px solid #8a6a3e;
 background:radial-gradient(circle at 38% 32%,#eaf4f7,#a9c8d4 60%,#7fa5b5);
 box-shadow:inset 0 0 0 3px #5d4630,0 4px 10px #0006;position:relative;
 display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:monospace}
.vigia b{font-size:22px;color:#22303d}.vigia span{font-size:11px;color:#33505f}
.vigia i{position:absolute;width:7px;height:7px;border-radius:50%;background:#5d4630}
.diario{background:repeating-linear-gradient(#f7efdb 0 27px,#e3d3ae 27px 28px);
 border:3px solid #3c2a18;border-radius:4px;padding:18px 22px 18px 52px;position:relative;
 box-shadow:0 6px 16px #0007;min-height:340px}
.diario:before{content:"";position:absolute;left:38px;top:0;bottom:0;width:2px;background:#c08a7a}
.diario h2{margin:0 0 10px;font-size:19px;letter-spacing:2px}
.achado{padding:7px 10px;margin:6px 0;border-left:5px solid #999;background:#fff8;cursor:pointer}
.achado.alto{border-color:#a63d2a}.achado.medio{border-color:#c98a2d}.achado.baixo{border-color:#5d7a52}
.achado b{font-family:monospace;font-size:14px}
.achado p{margin:2px 0;font-size:15px}.achado .rumo{font-style:italic;color:#5d4630}
.corda{height:14px;margin:16px 0;border-radius:7px;
 background:repeating-linear-gradient(45deg,#b99a68 0 8px,#8a6f45 8px 16px);box-shadow:0 2px 4px #0006}
textarea{width:100%;height:110px;font-family:monospace;background:#f7efdb;border:2px solid #3c2a18;border-radius:4px;padding:8px}
button.acao{font-family:Georgia,serif;background:#2e3d4d;color:#f3ead8;border:none;border-radius:4px;
 padding:9px 18px;font-size:16px;cursor:pointer;margin-top:8px}
.rodape{color:#e8dcc0;text-align:center;font-style:italic;margin-top:14px}
</style></head><body><div class="ponte">
<header class="janela"><h1>ARA 470 · TIMÃO<small>Cada pod, no seu rumo — auditor local de manifestos Kubernetes</small></h1>
<div class="mar" id="mar">mar de manifestos · vento local · sem cluster</div></header>
<div class="corda"></div>
<div class="painel">
 <section class="placa"><h2>TIMÃO · SEVERIDADE</h2>__RODA__
  <div class="filtro" id="filtro">
   <button data-sev="todos" class="ativo">todos</button><button data-sev="alto">alto</button>
   <button data-sev="medio">médio</button><button data-sev="baixo">baixo</button></div>
  <p>Gire o timão para filtrar os achados do diário.</p></section>
 <section><div class="vigias" id="vigias"></div>
  <div class="diario"><h2>DIÁRIO DE BORDO</h2><div id="achados">Carregando a demo…</div></div></section>
 <aside class="placa"><h2>TELÉGRAFO DE MÁQUINAS</h2>
  <div class="alavanca" id="alavanca"></div>
  <div class="posicoes"><span>PARAR</span><span>DEVAGAR</span><span>AVANTE</span></div>
  <div class="nota" id="nota">–</div><div id="resumo">nota da travessia</div>
  <div class="corda"></div>
  <h2>COLAR MANIFESTO</h2>
  <textarea id="texto" placeholder="cole YAML aqui — fica nesta máquina, segredo nunca é impresso"></textarea>
  <button class="acao" id="auditar">Auditar no local</button></aside>
</div>
<p class="rodape">100% local em 127.0.0.1:4700 · nunca fala com cluster · nunca imprime valor de Secret</p>
</div>
<script>
let dados=null,sev='todos',giro=0;
const $=id=>document.getElementById(id);
function rebites(){document.querySelectorAll('.vigia').forEach(v=>{
 for(let i=0;i<6;i++){const r=document.createElement('i'),a=i*Math.PI/3;
  r.style.left=(43+46*Math.cos(a))+'px';r.style.top=(43+46*Math.sin(a))+'px';v.appendChild(r);}})}
function desenha(){
 $('nota').textContent=dados.nota+'/100';
 $('resumo').textContent=dados.resumo.total+' achados · risco '+dados.risco;
 $('alavanca').style.transform='rotate('+({alto:-38,medio:0,baixo:38}[dados.risco])+'deg)';
 $('mar').textContent=dados.documentos+' documentos · '+dados.origem;
 $('vigias').innerHTML=Object.entries(dados.inventario).map(([k,v])=>
  `<div class="vigia" data-kind="${k}" title="filtrar ${k}"><b>${v}</b><span>${k}</span></div>`).join('');
 rebites();
 document.querySelectorAll('.vigia').forEach(v=>v.onclick=()=>desenhaAchados(v.dataset.kind));
 desenhaAchados(null);
}
function desenhaAchados(kind){
 const lista=dados.achados.filter(a=>(sev==='todos'||a.severidade===sev)&&(!kind||a.recurso.startsWith(kind+'/')));
 $('achados').innerHTML=lista.length?lista.map(a=>
  `<article class="achado ${a.severidade}"><b>${a.severidade.toUpperCase()} · ${a.regra}</b> — ${a.recurso}
   <p>${a.detalhe}</p><p class="rumo">rumo: ${a.correcao}</p></article>`).join('')
  :'<p>Mar calmo neste filtro: nenhum achado.</p>';
}
document.querySelectorAll('#filtro button').forEach(b=>b.onclick=()=>{
 sev=b.dataset.sev;giro+=90;$('timao').style.transform='rotate('+giro+'deg)';
 document.querySelectorAll('#filtro button').forEach(x=>x.classList.toggle('ativo',x===b));
 desenhaAchados(null);});
$('timao').onclick=()=>{const ordem=['todos','alto','medio','baixo'];
 document.querySelector(`#filtro button[data-sev="${ordem[(ordem.indexOf(sev)+1)%4]}"]`).click();};
$('auditar').onclick=async()=>{
 const r=await fetch('/api/scan',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({texto:$('texto').value})});
 if(!r.ok){$('achados').textContent='Manifesto recusado: '+(await r.json()).erro;return;}
 dados=await r.json();desenha();};
fetch('/api/demo').then(r=>r.json()).then(d=>{dados=d;desenha();});
</script></body></html>
""".replace("__RODA__", _roda_svg())
