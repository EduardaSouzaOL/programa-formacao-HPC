import re,subprocess,sys
import pandas as pd
# uso: python3 gera-apresentacao.py CAMPO/desafio-stack ENTREGA.md
DS=sys.argv[1]
E=open(sys.argv[2],encoding='utf-8').read()
# números recalculados dos dados brutos (medição oficial e escalabilidade)
v=lambda x,d=3:f'{x:.{d}f}'.replace('.',',')
R=pd.read_csv(DS+'/resultados-v2.csv'); ES=pd.read_csv(DS+'/escala.csv'); VA=pd.read_csv(DS+'/valida.csv')
VER={'serial':'serial','OpenMP 1×8':'omp','MPI 4×1':'mpi','híbrido 2×4':'hibrido'}
ref=R[(R['stack']=='gcc-O2')&(R['versao']=='serial')].tempo_s.median(); M={}; Q={}
for ver,k in VER.items():
    for f in ('O2','O3','nativo','fast'):
        for st in ('gcc','oneapi'):
            x=R[(R['stack']==f'{st}-{f}')&(R['versao']==k)].tempo_s; assert len(x)==30
            m=x.median(); q1,q3=x.quantile(.25),x.quantile(.75); Q[ver,f,st]=(q1,q3)
            cfg={'serial':(1,1),'omp':(1,8),'mpi':(4,1),'hibrido':(2,4)}[k]
            c=VA[(VA['stack']==st)&(VA['flags']==f)&(VA['versao']==k)&(VA['procs']==cfg[0])&(VA['threads']==cfg[1])]
            assert len(c)>=10 and c.ok.nunique()==1; bad=c.ok.iloc[0]==0
            M[ver,f,st]=(m,v(100*(q3-q1)/m,1),None if bad else v(ref/m,2),bad)
def esc(st,k,ps):
    t=[]
    for p in ps:
        d=R if (k,p) in (('omp',8),('mpi',4)) else ES
        t.append(d[(d['stack']==st+'-O3')&(d['versao']==k)&(d['threads' if k=='omp' else 'procs']==p)].tempo_s.median())
    return [t[0]/x for x in t]
VS=['serial','OpenMP 1×8','MPI 4×1','híbrido 2×4']; FL=['O2','O3','nativo','fast']
FN={'O2':'-O2','O3':'-O3','nativo':'nativo','fast':'fast'}
B,O='#2a78d6','#eb6834'; COR={'gcc':B,'oneapi':O}; NOME={'gcc':'gcc','oneapi':'oneAPI'}
# ---- barras
def painel(ver,sub):
    W,H=380,338; x0=62; sc=(W-x0-122)/0.56
    s=f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
    for t in (0,.2,.4):
        x=x0+t*sc; s+=f'<line x1="{x:.1f}" x2="{x:.1f}" y1="0" y2="308" stroke="{"#8a8f98" if t==0 else "#e3e5e8"}"/><text x="{x:.1f}" y="328" class="ax" text-anchor="middle">{v(t,1) if t else "0"}</text>'
    y=8
    for f in FL:
        s+=f'<text x="{x0-10}" y="{y+34}" class="fl" text-anchor="end">{FN[f]}</text>'
        for st in ('gcc','oneapi'):
            t,iqr,sp,bad=M[ver,f,st]; w=t*sc; c=COR[st]
            fill='url(#h)' if bad else c
            s+=f'<path d="M{x0} {y}h{w-4:.1f}a4 4 0 0 1 4 4v18a4 4 0 0 1 -4 4h-{w-4:.1f}z" fill="{fill}"/>'
            a1,a3=(x0+q*sc for q in Q[ver,f,st]); s+=f'<path d="M{a1:.1f} {y+13}H{a3:.1f}M{a1:.1f} {y+8}v10M{a3:.1f} {y+8}v10" stroke="#1c2026" stroke-width="1.5" fill="none"/>'
            s+=f'<text x="{max(x0+w,a3)+7:.1f}" y="{y+18}" class="vl">'+(f'<tspan fill="#b3261e" font-weight="700">✗ </tspan>' if bad else '')+f'{v(t)}<tspan class="iq"> · {iqr}%</tspan></text>'
            y+=28
        y+=20
    return f'<div class="pan"><h3>{ver[0].upper()+ver[1:]}</h3><p>{sub}</p>{s}</svg></div>'
hatch=f'<svg width="0" height="0" style="position:absolute"><defs><pattern id="h" width="7" height="7" patternTransform="rotate(45)" patternUnits="userSpaceOnUse"><rect width="7" height="7" fill="#fbe3d9"/><rect width="3" height="7" fill="{O}"/></pattern></defs></svg>'
# ---- linhas
def linhas(tit,ps,dados,lab):
    W,H=400,370;x0,y0=40,325; X=lambda p:x0+(p-1)*300/7; Y=lambda s:y0-(s-0)*300/8
    s=f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
    for t in (0,2,4,6,8): s+=f'<line x1="{x0}" x2="{X(8)}" y1="{Y(t)}" y2="{Y(t)}" stroke="{"#8a8f98" if t==0 else "#e3e5e8"}"/><text x="{x0-10}" y="{Y(t)+5}" class="ax" text-anchor="end">{t}</text>'
    for p in (1,2,4,8): s+=f'<text x="{X(p)}" y="{y0+22}" class="ax" text-anchor="middle">{p}</text>'
    pm=ps[-1]
    s+=f'<line x1="{X(1)}" y1="{Y(1)}" x2="{X(pm)}" y2="{Y(pm)}" stroke="#a5aab2" stroke-width="1.5"/><text x="{X(pm)-8 if pm==8 else X(pm)-10}" y="{Y(pm)+(4 if pm==8 else -10)}" class="ax" text-anchor="end">ideal</text>'
    for st in ('gcc','oneapi'):
        d=dados[st]; s+=f'<polyline fill="none" stroke="{COR[st]}" stroke-width="2.5" points="{" ".join(f"{X(p):.1f},{Y(q):.1f}" for p,q in zip(ps,d))}"/>'
        for p,q in zip(ps,d): s+=f'<circle cx="{X(p):.1f}" cy="{Y(q):.1f}" r="5" fill="{COR[st]}" stroke="#fff" stroke-width="2"/>'
        s+=f'<text x="{X(pm)+10}" y="{Y(d[-1])+lab[st]}" class="vl">{v(d[-1],2)}</text>'
    return f'<div class="pan"><h3>{tit[0]}</h3><p>{tit[1]}</p>{s}</svg></div>'
leg=f'<span class="k" style="background:{B}"></span>gcc + Open MPI<span class="k" style="background:{O};margin-left:26px"></span>oneAPI'
N=0
def S(tit,body,cls='',tag=None):
    global N;N+=1
    return f'<section class="{cls}">{'<div class=tag><b>'+tag[0]+'</b>'+tag[1]+'</div>' if tag else ''}<h2>{tit}</h2>{body}<footer><span>Stacks de software: contador de letras</span><span>@@N@@</span></footer></section>'
P=[]
N+=1
P.append('''<section class="capa"><div><p class="meta">Formação HPC 2026/2027 · CESAR School</p>
<h1>A stack e as flags mudam o tempo e o resultado do contador de letras?</h1>
<p class="resp">Com -O2 e -O3, o tempo muda pouco entre as stacks. Já o resultado depende das flags: 4 das 32 combinações contam letras a menos.</p></div>
<p class="meta">Maria Eduarda S Oliveira (Duda) · medições de 10/12/2026</p></section>''')
P.append(S('A fronteira muda entre as versões: só o MPI e o híbrido contam a leitura','''
<div class="two"><div><h3>Sistema</h3><table class="t"><tr><td>CPU</td><td>i7-11390H, 4 núcleos e 8 threads, AVX-512</td></tr><tr><td>Ambiente</td><td>Ubuntu 26.04, uma imagem Docker por stack</td></tr><tr><td>Entrada</td><td>texto de 256 MiB</td></tr><tr><td>Controle</td><td>governador <i>performance</i>, turbo desligado</td></tr></table>
<h3 style="margin-top:30px">Métricas</h3><table class="t"><tr><td>Tempo (s)</td><td>menor é melhor</td></tr><tr><td>Speedup</td><td>maior é melhor, sempre com a base declarada</td></tr><tr><td>Corretude</td><td>saída idêntica à da serial gcc -O2</td></tr></table></div>
<div><h3>O que entra no tempo medido</h3><table class="g"><tr><th></th><th>Ler o arquivo</th><th>Contar</th><th>Juntar (MPI)</th></tr>
<tr><td>Serial</td><td class="n">fora</td><td class="s">dentro</td><td class="n">não há</td></tr><tr><td>OpenMP</td><td class="n">fora</td><td class="s">dentro</td><td class="n">não há</td></tr><tr><td>MPI</td><td class="s">dentro</td><td class="s">dentro</td><td class="s">dentro</td></tr><tr><td>Híbrido</td><td class="s">dentro</td><td class="s">dentro</td><td class="s">dentro</td></tr></table>
<p class="nota">Por isso comparo as stacks dentro de cada versão. OpenMP contra MPI não seria uma comparação justa com estes tempos.</p></div></div>''',tag=('Fronteira e métricas', 'Qual é a fronteira do sistema?')))
P.append(S('Fatorial completo: 32 combinações, 30 repetições de cada','''
<div class="fat"><div><b>2</b><h3>stacks</h3><p><strong>gcc</strong><br>GCC 15.2, Open MPI 5.0.10, libgomp</p><p><strong>oneAPI</strong><br>icx 2026.2.1, Intel MPI 2021.19, libiomp5</p></div><i>×</i>
<div><b>4</b><h3>conjuntos de flags</h3><p><strong>-O2</strong>: a base</p><p><strong>-O3</strong>: otimização mais agressiva</p><p><strong>nativo</strong>: -O3 -march=native, libera o AVX-512</p><p><strong>fast</strong>: nativo mais -ffast-math</p></div><i>×</i>
<div><b>4</b><h3>versões do programa</h3><p><strong>Serial</strong></p><p><strong>OpenMP 1×8</strong>: 8 threads</p><p><strong>MPI 4×1</strong>: 4 processos</p><p><strong>Híbrido 2×4</strong>: 2 processos com 4 threads</p></div></div>
<div class="tres"><p><strong>Por que não 2<sup>k</sup></strong><br>Flags e versões têm 4 níveis. O fatorial completo também mostra se um fator depende do outro.</p><p><strong>Medição</strong><br>Em cada combinação, 30 repetições do gcc e depois 30 do oneAPI, com 1 aquecimento antes de cada série. Mediana e IQR.</p><p><strong>Critério de empate</strong><br>Diferença abaixo de 10% entre versões paralelas conta como empate.</p></div>''',tag=('Fatores e níveis', 'O que usar quando há mais de dois níveis?')))
grid='<table class="g ok"><tr><th></th><th colspan="4">gcc</th><th colspan="4">oneAPI</th></tr><tr><th></th>'+('<th>Serial</th><th>OpenMP</th><th>MPI</th><th>Híbrido</th>'*2)+'</tr>'
for f in FL: grid+=f'<tr><td>{FN[f]}</td>'+''.join('<td class="x">✗</td>' if M[ver,f,st][3] else '<td class="c">✓</td>' for st in ('gcc','oneapi') for ver in VS)+'</tr>'
grid+='</table>'
def cel(xs,cl): return '<div class="cels">'+''.join(f'<span class="{c}">{x}</span>' for x,c in zip(xs,cl))+'</div>'
P.append(S('28 de 32 combinações acertam; o icx com AVX-512 erra em quatro',f'''
<div class="two w"><div>{grid}<p class="nota">Entrada de 64 MiB, 10 execuções por combinação, saída inteira comparada com a da serial gcc -O2. Uma terceira stack, LLVM, acertou as suas 16.</p>
<div class="big"><b>−7,9%</b><span>52.642.912 letras no histograma, em vez de 57.170.256. O total é sempre o mesmo, com 1 ou 8 threads.</span></div></div>
<div><h3>Por que erra</h3><p>O icx vetoriza a <code>reduction</code> do histograma e soma 4 letras por vez, sem verificar se há letras repetidas no grupo.</p>
{cel(['e','t','e','a'],['r','','r',''])}<p class="cap">Os dois “e” leem o mesmo contador, somam 1 e gravam por cima um do outro. Um deles se perde.</p>
<p><strong>Não é condição de corrida:</strong> o erro aparece com 1 thread, e o gcc acerta com as mesmas flags.</p><p><strong>O que evita:</strong> <code>-march=core-avx2</code>, <code>-fno-vectorize</code> ou histograma local com <code>critical</code>.</p></div></div>''',tag=('Validação', 'É preciso medir corretude junto com desempenho?')))
P.append(S('Com -O3, o oneAPI fica 8% à frente no OpenMP: empate pelo critério de 10%',hatch+f'''<p class="leg">{leg}<span class="k" style="background:repeating-linear-gradient(45deg,{O} 0 3px,#fbe3d9 3px 6px);margin-left:26px"></span>✗ resultado errado<span class="r">Mediana em segundos · traço = Q1 a Q3 · % = IQR/mediana</span></p>
<div class="pans">{painel(VS[1],'só a contagem')}{painel(VS[2],'leitura e contagem')}{painel(VS[3],'leitura e contagem')}</div>
<div class="tres b"><p><strong>Entre as stacks:</strong> com -O2 e -O3, só o OpenMP -O2 passa de 10% (11%), e ali o gcc teve IQR de 16,2%.</p><p><strong>Em outra medição, parcial:</strong> no OpenMP -O3 a ordem se inverteu. gcc 0,201 s, oneAPI 0,249 s (IQR de 56%).</p><p><strong>Interação entre stack e flags:</strong> de -O2 para nativo, a serial do gcc fica igual (1,05 s). A do oneAPI vai de 1,01 para 1,52 s.</p></div>''',tag=('Análise dos tempos', 'A stack muda o tempo?')))
g=linhas(('OpenMP','threads'),[1,2,4,8],{q:esc(q,'omp',[1,2,4,8]) for q in ('gcc','oneapi')},{'gcc':14,'oneapi':0})
h=linhas(('MPI','processos'),[1,2,4],{q:esc(q,'mpi',[1,2,4]) for q in ('gcc','oneapi')},{'gcc':3,'oneapi':16})
P.append(S('As duas stacks escalam quase igual até os 4 núcleos físicos',f'''<p class="leg">{leg}<span class="r">Speedup com -O3, cada stack contra ela mesma com p = 1</span></p>
<div class="pans e">{g}{h}<div class="lado"><h3>O mesmo tempo, dois speedups</h3><p>oneAPI -O3, 8 threads: <strong>0,194 s</strong></p><table class="t"><tr><td class="num">5,43</td><td>contra a serial gcc -O2<br>(1,054 s)</td></tr><tr><td class="num">5,66</td><td>contra ele mesmo com 1 thread (1,098 s)</td></tr></table><p>Com 8 threads são 2 por núcleo. O ganho sobre 4 threads é menor, e a diferença entre as stacks chega a 8%.</p></div></div>''',tag=('Análise das razões', 'Como reportar speedup sem cair no jogo das razões?')))
P.append(S('O que o experimento responde, e o que fica para a GPU','''<table class="full d q"><tr><th>Pergunta do projeto</th><th>O que este experimento mostra</th><th>O que falta na GPU</th></tr>
<tr><td>Qual é a fronteira?</td><td>Ela decide o que se pode comparar: a leitura conta no MPI e não conta no OpenMP.</td><td>Escolher entre a GPU e o nó inteiro</td></tr>
<tr><td>Mais de dois níveis?</td><td>O fatorial completo 2 × 4 × 4 coube em 23 minutos e mostrou a interação.</td><td>Definir os níveis de frequência e tensão</td></tr>
<tr><td>Corretude junto?</td><td>Sim. Quatro combinações erram, e o compilador não avisa.</td><td>Taxa de erro ao lado da energia</td></tr>
<tr><td>Como reportar razões?</td><td>Publicar os segundos e declarar a base: 5,43 ou 5,66 para o mesmo tempo.</td><td>A mesma regra para GFLOPS/W</td></tr>
<tr><td>Como confiar na medição?</td><td>Uma medição inteira foi descartada: governador e turbo estavam errados.</td><td>Conferir o contador de energia com um medidor externo</td></tr>
<tr><td>Qual métrica de energia?</td><td>Não responde: aqui só medi tempo.</td><td>Escolher joules ou GFLOPS/W</td></tr></table>''',tag=("Do experimento ao projeto","Seis perguntas de design experimental")))
P.append(S('Limites do experimento e próximo passo','''<div class="two"><div><h3>Limites</h3><ul><li>Uma máquina e um programa. Não vale para outros códigos sem medir de novo.</li><li>15 das 24 combinações paralelas passaram do meu critério de IQR de 5%. Navegador e Slack estavam abertos.</li><li>A medição com LLVM parou no meio, então essa stack fica fora da comparação de tempo.</li><li>A causa do erro do icx foi confirmada na versão 2026.2.0, em outra máquina, com o mesmo total errado.</li></ul></div><div><h3>Próximo passo</h3><p>Medir as três stacks até o fim, com os programas fechados. O script agora recusa execução com resultado errado.</p></div></div>'''))
DES=S('Design: 32 combinações, comparadas só dentro de cada versão','''<div class="two"><div><h3>Fatores e níveis</h3><table class="t f"><tr><td>2</td><td><strong>stacks</strong><br>gcc com Open MPI, oneAPI com Intel MPI</td></tr><tr><td>4</td><td><strong>conjuntos de flags</strong><br>-O2, -O3, nativo (AVX-512), fast</td></tr><tr><td>4</td><td><strong>versões</strong><br>serial, OpenMP, MPI, híbrido</td></tr></table><p class="nota">Fatorial completo, 30 repetições de cada, mediana e IQR. Um <span class="nb">i7-11390H</span> de 4 núcleos, texto de 256 MiB.</p></div>
<div><h3>Fronteira: o que entra no tempo medido</h3><table class="g"><tr><th></th><th>Ler o arquivo</th><th>Contar</th></tr><tr><td>Serial</td><td class="n">fora</td><td class="s">dentro</td></tr><tr><td>OpenMP</td><td class="n">fora</td><td class="s">dentro</td></tr><tr><td>MPI</td><td class="s">dentro</td><td class="s">dentro</td></tr><tr><td>Híbrido</td><td class="s">dentro</td><td class="s">dentro</td></tr></table><p class="nota">OpenMP contra MPI não seria uma comparação justa com estes tempos.</p></div></div>''',tag=("Fronteira, fatores e níveis","O que comparar, e com quantos níveis?"))
CON=S('Conclusão: validar primeiro, e só depois comparar tempos','''<div class="two"><div><h3>O que o experimento mostra</h3><ol><li><strong>Medir sem validar deixa passar resultado errado.</strong> As 4 combinações inválidas tinham tempos de aparência normal.</li><li><strong>Escolha segura: gcc <span class="nb">-O2</span>.</strong> O oneAPI -O3 teve o menor tempo, 0,194 s, mas empatado com o gcc <span class="nb">-O3</span>.</li><li><strong>Não usar icx com -march=native</strong> neste código.</li></ol><p class="nota">Limites: uma máquina, um programa e IQR acima de 5% em 15 das 24 combinações paralelas.</p></div>
<div><h3>O que responde sobre design</h3><table class="t p"><tr><td>Fronteira</td><td>Define o que se pode comparar</td></tr><tr><td>Níveis</td><td>O fatorial completo mostrou que o efeito das flags depende da stack</td></tr><tr><td>Corretude</td><td>Precisa ser medida junto com o tempo</td></tr><tr><td>Razões</td><td>Declarar a base: 0,194 s dá speedup de 5,43 ou de 5,66</td></tr><tr><td>Energia</td><td>Não medi. Fica para o projeto de GPU</td></tr></table></div></div>''',tag=("Do experimento ao projeto","O que levo para o próximo design?"))
r='<table class="full"><tr><th rowspan="2">Versão</th><th rowspan="2">Flags</th><th colspan="3">gcc</th><th colspan="3">oneAPI</th></tr><tr>'+'<th>Tempo (s)</th><th>IQR</th><th>Speedup</th>'*2+'</tr>'
for ver in VS:
    for i,f in enumerate(FL):
        r+=f'<tr class="{"top" if i==0 else ""}">'+(f'<td rowspan="4">{ver[0].upper()+ver[1:]}</td>' if i==0 else '')+f'<td class="l">{FN[f]}</td>'
        for st in ('gcc','oneapi'):
            t,q,sp,bad=M[ver,f,st]
            r+=f'<td>{"<b class=bad>✗</b> " if bad else ""}{v(t)}</td><td>{q}%</td><td>{sp or "inválido"}</td>'
        r+='</tr>'
P.append(S('Tabela completa: mediana, IQR e speedup das 32 combinações',r+'</table><p class="nota">Speedup contra a serial gcc -O2 (1,054 s). O tempo do MPI e do híbrido inclui a leitura do arquivo, e o da serial não.</p>','ap'))
P.append(S('Dificuldades de compilação e execução, e como resolvi','''<table class="full d"><tr><th>Dificuldade</th><th>Causa</th><th>Solução</th></tr>
<tr><td>Docker build sem DNS</td><td>O DNS do host só responde por IPv6</td><td><code>--network=host</code></td></tr>
<tr><td><code>icx</code> e <code>mpirun</code> não encontrados</td><td>O oneAPI precisa carregar o <code>setvars.sh</code></td><td><code>ENTRYPOINT</code> que carrega o ambiente antes de cada comando</td></tr>
<tr><td><code>mpirun --bind-to core</code> abortava</td><td>O seccomp do Docker bloqueia as chamadas de afinidade</td><td><code>--cap-add=SYS_NICE</code></td></tr>
<tr><td>Intel MPI travava com 4 processos</td><td>O <code>docker run -i</code> repassava a entrada ao rank 0, que nunca a lê</td><td>Sem <code>-i</code> no MPI e no híbrido, nas duas stacks</td></tr>
<tr><td>Afinidade diferente entre as stacks</td><td>Cada MPI usa opções próprias</td><td>Opções equivalentes para cada uma, conferidas antes de medir</td></tr>
<tr><td>Primeira medição inválida</td><td>O PC reiniciou e voltou a <i>powersave</i> com turbo</td><td>Medição descartada; o script agora se recusa a medir assim</td></tr></table>
<p class="nota"><strong>Dependências:</strong> compilador C99, MPI, runtime OpenMP e libc. O programa não usa BLAS, LAPACK nem FFT, então as bibliotecas comparadas são o MPI e o runtime OpenMP.</p>''','ap'))
df=re.search(r'```dockerfile\n(.*?)```',E,re.S)[1].strip().replace('&','&amp;').replace('<','&lt;')
P.append(S('Definition file da configuração mais rápida: oneAPI -O3',f'''<pre>{df}</pre><div class="two k2"><div><h3>Construir e compilar</h3><pre>docker build --network=host -t stack-oneapi \\
    -f Dockerfile.oneapi .
docker run --rm -u $(id -u):$(id -g) \\
    -v "$PWD/..":/work -w /work/desafio-stack \\
    stack-oneapi make STACK=oneapi OPT=O3</pre></div><div><h3>Executar com 8 threads</h3><pre>docker run --rm -i -e OMP_NUM_THREADS=8 \\
    -e OMP_PLACES=threads -e OMP_PROC_BIND=close \\
    -v "$PWD/..":/work -w /work/desafio-stack \\
    stack-oneapi bin/oneapi-O3/omp-reduction \\
    &lt; ../desafio-hibrido/entradas/grande.txt</pre></div></div><p class="nota">O repositório da Intel não fixa a versão: um build futuro pode trazer outro icx. O experimento usou o 2026.2.1.</p>''','ap'))
capa,fr,fa,va,te,ra,pe,li,tab,dif,dock=P
P=[capa,DES,va,te,CON]+[x.replace('<section class="','<section class="').replace('@@N@@','Apoio · @@N@@') for x in (fr,fa,ra,pe,li,tab,dif,dock)]
P=[x.replace('@@N@@',str(n)) for n,x in enumerate(P,1)]
css='''@page{size:1280px 720px;margin:0}*{box-sizing:border-box}body{margin:0;font:21px/1.42 Inter;color:#1c2026;-webkit-print-color-adjust:exact}
.t.f td:first-child{font:600 44px/1 "Inter Display";color:#1c2026;width:64px}.t.p td:first-child{color:#1c2026;font-weight:600}.nb{white-space:nowrap}.tag{font-size:16px;color:#4d545e;margin:-8px 0 8px}.tag b{color:#1c2026;font-weight:600;margin-right:14px}.full.q{font-size:19px}.q td:first-child{font-weight:600;width:250px}.q td:last-child{width:330px}section{width:1280px;height:720px;padding:40px 60px 0;position:relative;break-after:page;overflow:hidden;background:#fff}section:last-child{break-after:auto}
h1{font:600 54px/1.14 "Inter Display";letter-spacing:-.015em;margin:20px 0 28px;max-width:1010px}h2{font:600 32px/1.2 "Inter Display";letter-spacing:-.01em;margin:0 0 22px}h3{font-size:21px;font-weight:600;margin:0 0 10px}p{margin:0 0 12px}
.capa{display:flex;flex-direction:column;justify-content:space-between;padding:70px 80px 56px;background:#14233a;color:#fff}.capa .resp{font-size:27px;line-height:1.4;max-width:900px;color:#dbe4f0}.meta{font-size:19px;color:#b3c2d6;margin:0}
footer{position:absolute;left:60px;right:60px;bottom:20px;display:flex;justify-content:space-between;font-size:13px;color:#69707a}
.two{display:grid;grid-template-columns:1fr 1fr;gap:56px}.two.w{grid-template-columns:1.18fr 1fr}
table{border-collapse:collapse;width:100%}.t td{padding:9px 0;border-bottom:1px solid #e3e5e8;vertical-align:top}.t td:first-child{color:#59606b;width:120px}.t td.num{font:600 34px/1.2 "Inter Display";color:#1c2026;width:96px}
.g th{font-size:16px;font-weight:600;padding:8px 6px}.g td{border:2px solid #fff;padding:15px 8px;text-align:center}.g td:first-child{text-align:left;font-weight:600;padding-left:0}.g .s{background:#d5e4f7}.g .n{background:#f1f2f4;color:#59606b}
.ok th{font-size:15px;padding:5px 2px}.ok td{padding:9px 2px;font-size:20px}.ok td:first-child{font-size:18px}.ok .c{background:#eef1f4;color:#3c4550}.ok .x{background:#b3261e;color:#fff;font-weight:700}
.nota{font-size:17px;color:#4d545e;margin-top:16px}.big{display:flex;gap:22px;align-items:center;margin-top:20px}.big b{font:600 54px/1 "Inter Display";color:#b3261e;white-space:nowrap}.big span{font-size:19px}
code{font:.88em "DejaVu Sans Mono"}.cels{display:flex;gap:6px;margin:16px 0 10px}.cels span{width:58px;height:52px;background:#eef1f4;display:grid;place-items:center;font:600 24px "DejaVu Sans Mono"}.cels .r{background:#f8dcd9;color:#8f1d17}.cap{font-size:17px;color:#4d545e;margin-bottom:18px}
.fat{display:grid;grid-template-columns:1fr 30px 1fr 30px 1fr;gap:18px}.fat>i{font:300 40px Inter;color:#69707a;text-align:center;padding-top:6px}.fat b{font:600 58px/1 "Inter Display"}.fat h3{margin:6px 0 14px}.fat p{margin-bottom:11px;font-size:20px}
.tres{display:grid;grid-template-columns:repeat(3,1fr);gap:40px;border-top:1px solid #cfd3d8;padding-top:20px;margin-top:26px;font-size:20px}.tres.b{font-size:16.5px;margin-top:12px;padding-top:14px}
.leg{font-size:16px;margin:-10px 0 14px;display:flex;align-items:center}.k{width:14px;height:14px;border-radius:3px;margin-right:8px;display:inline-block}.leg .r{margin-left:auto;color:#4d545e}
.pans{display:grid;grid-template-columns:repeat(3,380px);gap:10px}.pan h3{margin:0}.pan p{font-size:15px;color:#4d545e;margin:0 0 10px}.pans.e{grid-template-columns:400px 400px 1fr;margin-top:26px}.lado{padding-top:0}.lado table{margin-bottom:20px}
svg text{font-family:Inter;fill:#1c2026}.ax{font-size:14px;fill:#59606b!important}.fl{font-size:15px;font-weight:600}.vl{font-size:15px;font-weight:600}.iq{font-weight:400;fill:#59606b;font-size:13px}
ol,ul{margin:0;padding-left:24px}li{margin-bottom:13px}
.full{font-size:15px}.full th{font-weight:600;text-align:right;padding:4px 12px;border-bottom:1px solid #8a8f98}.full td{text-align:right;padding:3.5px 12px;font-variant-numeric:tabular-nums}.full tr.top td{border-top:1px solid #cfd3d8}.full th:nth-child(-n+2),.full td[rowspan],.full tr td:first-child{text-align:left}.full td[rowspan]{font-weight:600;vertical-align:top}.full tr:first-child th[colspan]{text-align:center}.bad{color:#b3261e}.full td.l{text-align:left}.full tr:nth-child(2) th{text-align:right!important}.ok{table-layout:fixed}.svgl{}svg .vl{paint-order:stroke;stroke:#fff;stroke-width:5px;stroke-linejoin:round}
.full.d{font-size:17px}.full.d td,.full.d th{text-align:left;padding:11px 14px 11px 0;border-bottom:1px solid #e3e5e8;vertical-align:top}
pre{font:12.5px/1.45 "DejaVu Sans Mono";background:#f3f5f7;padding:13px 16px;margin:0 0 16px}.k2{gap:24px}.k2 pre{margin:0}.k2 h3{font-size:16px;margin-bottom:6px}.ap h2{font-size:27px;margin-bottom:18px}.ap .nota{font-size:15px;margin-top:12px}'''
open('deck.html','w').write(f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Stacks de software: contador de letras</title><style>{css}</style>{"".join(P)}</html>')
subprocess.run(['google-chrome','--headless','--no-sandbox','--no-pdf-header-footer','--print-to-pdf=deck.pdf','deck.html'],capture_output=True)
