# Assistente "Pergunte aos dados" — publicação (Gemini gratuito + Cloudflare)

A página de IA do Observatório não pede chave ao visitante. Quem guarda a chave
é um programinha intermediário (Cloudflare Worker, plano gratuito) que recebe a
pergunta, junta os dados públicos do site, chama o Gemini e devolve a resposta.

São três passos, uma única vez. Não precisa instalar nada.

## 1. Criar a chave gratuita do Gemini

1. Acesse <https://aistudio.google.com> e entre com sua conta Google.
2. Clique em **Get API key** (no menu lateral) e depois em **Create API key**.
3. Copie a chave gerada e guarde. **Não cole a chave no site nem mande para
   ninguém** — ela vai só no passo 2, no campo de segredo da Cloudflare.

Sobre a faixa gratuita: o Google oferece um limite de uso sem custo, por minuto
e por dia. Se o limite estourar, o assistente responde que atingiu o limite do
momento e volta quando a janela renova — não gera cobrança, porque não há cartão
cadastrado. Atenção: na faixa gratuita, o Google pode usar as perguntas e
respostas para melhorar os modelos dele. Por isso a página avisa para não enviar
dados pessoais; as perguntas são sobre dados públicos de chuva, rios e alertas.

## 2. Criar o Worker na Cloudflare

1. Crie uma conta gratuita em <https://dash.cloudflare.com/sign-up> (e-mail e
   senha, sem cartão).
2. No painel, menu **Workers & Pages** → **Create** → **Create Worker**.
3. Dê o nome `observatorio-ia` e clique em **Deploy** (ele publica um exemplo).
4. Clique em **Edit code**, apague todo o código de exemplo e cole o conteúdo
   inteiro do arquivo `worker.js` desta pasta. Clique em **Deploy** de novo.
5. Volte à página do Worker: **Settings** → **Variables and Secrets** →
   **Add** → tipo **Secret**, nome `GEMINI_API_KEY`, valor = a chave do passo 1.
   Salve e faça **Deploy** mais uma vez, se o painel pedir.
6. Copie a URL do Worker, algo como
   `https://observatorio-ia.SEU-SUBDOMINIO.workers.dev`.

Opcional, mas é o que faz o teto diário existir: para o limite de 20
perguntas por pessoa por dia valer, crie um namespace KV (**Storage &
Databases** → **KV** → criar, nome livre) e vincule ao Worker em
**Settings** → **Bindings** → **Add** → **KV namespace**, com o nome de
variável `LIMITE`. **Sem o KV não há teto diário**: vale só o limite de 5
perguntas por minuto por IP, em memória — o site não deve anunciar
"20 por dia" enquanto o KV não estiver vinculado.

## 3. Ligar o site ao Worker

1. No arquivo `assets/js/app.js` do site, ache a linha
   `const IA_ENDPOINT = 'https://observatorio-ia.SEU-SUBDOMINIO.workers.dev';`
   e troque pela URL copiada no passo 2.
2. Suba o site atualizado (zip por cima da pasta do repositório, `git add .`,
   commit, push).
3. Abra a página **Pergunte aos dados** e faça uma pergunta de teste.

## Como funciona e limites

- Só aceita perguntas vindas do site (`https://tittao.github.io`) e de
  `localhost:8000` para teste local.
- Pergunta de até 2.000 caracteres; histórico limitado. Limite por IP:
  20 perguntas por dia **somente com o KV `LIMITE` vinculado**; sem KV,
  5 por minuto em memória e nenhum teto diário.
- Os dados vêm dos JSONs públicos do próprio site, com cache de 30 minutos:
  quando o site atualiza os dados, o assistente acompanha em até meia hora.
  Inclui finanças municipais (`data/financas.json`: Siconfi, BCB/IPCA/Selic,
  IBGE) desde a v1.6. Se um JSON faltar no site, só aquele tema sai do
  contexto, com a ausência declarada — a IA não cai inteira. Avisos INMET
  encerrados ficam fora do contexto mesmo com fim futuro.
- O "dia" do limite de 20 perguntas (KV) é o dia em America/Sao_Paulo:
  vira à meia-noite de Brasília, não às 21h.
- **Atualizar o Worker já publicado**: painel da Cloudflare → Workers &
  Pages → `observatorio-ia` → **Edit code** → apagar tudo e colar o
  `worker.js` inteiro desta pasta → **Deploy**. Segredos e o binding
  `LIMITE` continuam os mesmos; não precisa reconfigurar nada.
- A IA é instruída a responder só com os dados da ferramenta, citar fonte e
  período e declarar quando o dado não existe. Mesmo assim, confira números
  importantes nas telas da ferramenta.
- Modelo: o Worker tenta uma lista de fallback de modelos rápidos do
  Gemini (foi o que corrigiu o timeout HTTP 524). A variável opcional
  `GEMINI_MODEL` só define um modelo preferido, tentado primeiro — o
  fallback continua depois dele. Não fixe um modelo único no
  `wrangler.toml`. Para trocar de provedor no futuro, só o Worker muda;
  o site continua igual.
