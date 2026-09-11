# Recuperação do NEOXY — roteiro para o computador da loja

Situação em 11/09/2026: o computador da loja ficou inacessível. Com ele caíram,
ao mesmo tempo e pela mesma causa:

| Sintoma | Onde aparece |
|---|---|
| "Sem conexão com o NEOXY" | Celular, em `192.168.1.15` |
| Sessões "Desconectado" | App do Claude |
| `claude rc` não conecta | Terminal |

O sistema registrou o erro como `computer_unreachable` (`recoverable: true`).
Não são três problemas: é um só. Todos os passos abaixo rodam **no computador
da loja**, na ordem apresentada.

---

## Passo 1 — A máquina está ligada e acordada?

Suspensão automática é a causa mais comum. Mexa no mouse e confira se o Windows
não reiniciou sozinho por atualização durante a noite.

Enquanto isso não estiver resolvido, nenhum passo seguinte funciona.

## Passo 2 — O NEOXY está rodando?

No próprio computador, abra no navegador:

    http://localhost:PORTA        (a porta que o NEOXY usa)

- **Abriu** → o servidor está de pé, o problema é de rede: vá para o Passo 3.
- **Não abriu** → o serviço caiu (típico após reiniciar o Windows). Suba de novo
  pelo comando de sempre e confirme que o terminal permanece aberto.

> Deixar pendente: configurar o NEOXY para iniciar junto com o Windows. Sem isso,
> todo reinício derruba a loja.

## Passo 3 — O IP mudou?

Este é o mais traiçoeiro. O roteador distribui IP por DHCP e, depois de um
reinício, o computador pode ter trocado de endereço — aí o `192.168.1.15`
gravado no celular aponta para o nada.

    ipconfig            (Windows)
    ip addr             (Linux / macOS: ifconfig)

Procure o IPv4 da rede local (algo como `192.168.1.x`).

- **Continua `.15`** → não era isso.
- **Mudou** → era isso. Acesse pelo novo IP no celular.

**Correção definitiva:** reserve o IP fixo no roteador (DHCP reservation, pelo
endereço MAC). Sem isso o problema volta a cada reinício.

## Passo 4 — Subir o código para o GitHub

Este é o passo que destrava o desenvolvimento remoto. Hoje o repositório
`Datacaixa-Neo-Enterprise-X` tem apenas 3 arquivos (`.gitignore`, `LICENSE`,
`README.md`): **todo o código do NEOXY existe só neste computador.**

Enquanto continuar assim:
- nenhuma sessão na nuvem consegue ler, revisar ou alterar o sistema;
- um problema de disco leva junto todo o trabalho.

Na pasta do NEOXY:

    git status                       # confira o que vai subir
    git add -A
    git commit -m "NEOXY: estado atual da loja"
    git push -u origin main

Antes do `git add`, confirme que senhas, tokens e `.env` estão no `.gitignore`.
**O repositório é público.**

## Passo 5 — Reconectar a sessão do Claude

Na pasta do projeto:

    claude rc

A sessão "Melhorar o sistema" está `IDLE`, não encerrada — o histórico desde
02/09 continua lá e deve voltar ao reconectar.

## Passo 6 — (Opcional) Acesso de fora da loja

Só depois de revisar a autenticação. Expor o PDV à internet significa que a API
do caixa — incluindo `/api/desligar` — fica alcançável de qualquer lugar.

    cloudflared tunnel --url http://localhost:PORTA

Isso dá uma URL temporária para teste. Para uso real, o caminho é: domínio
próprio (`.com.br` no Registro.br, ~R$ 40/ano) + túnel nomeado + Cloudflare
Access na frente. Instale o `cloudflared` **como serviço**, senão ele não sobe
sozinho após reiniciar.

---

## Checklist

- [ ] Computador ligado e sem suspensão automática
- [ ] NEOXY respondendo em `localhost`
- [ ] IP confirmado no `ipconfig`
- [ ] IP fixo reservado no roteador
- [ ] Celular voltou a acessar
- [ ] `.env` e senhas fora do commit
- [ ] `git push` concluído
- [ ] `claude rc` reconectado
- [ ] NEOXY configurado para iniciar com o Windows
