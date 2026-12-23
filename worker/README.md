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

Opcional: para o limite de 20 perguntas por pessoa por dia valer de forma
persistente, crie um namespace KV (**Storage & Databases** → **KV** → criar,
nome livre) e vincule ao Worker em **Settings** → **Bindings** → **Add** →
**KV namespace**, com o nome de variável `LIMITE`. Sem isso, o Worker usa um
limite por minuto em memória, que já segura abuso grosseiro.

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
- Pergunta de até 2.000 caracteres; histórico limitado; 20 perguntas por IP
  por dia (com KV) ou 5 por minuto (sem KV).
- Os dados vêm dos JSONs públicos do próprio site, com cache de 30 minutos:
  quando o site atualiza os dados, o assistente acompanha em até meia hora.
- A IA é instruída a responder só com os dados da ferramenta, citar fonte e
  período e declarar quando o dado não existe. Mesmo assim, confira números
  importantes nas telas da ferramenta.
- Para trocar o modelo, adicione a variável `GEMINI_MODEL` nas configurações
  do Worker (padrão: `gemini-2.0-flash`). Para trocar de provedor no futuro,
  só o Worker muda; o site continua igual.
