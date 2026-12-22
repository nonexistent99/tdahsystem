# Prumo para Mac

App de Mac (macOS 13 Ventura ou mais novo, incluindo o macOS 15 Sequoia) que abre o Prumo numa janela própria, com ícone no Dock, menu em português e microfone para gravar o despejo. Ele usa o mesmo servidor e a mesma conta do WhatsApp e do celular.

## Baixar e instalar

Use o zip do seu tipo de Mac (menu  > Sobre Este Mac > "Chip" ou "Processador"):

| Seu Mac | Arquivo |
|---|---|
| Chip Apple (M1, M2, M3, M4) | `Prumo-mac-apple-silicon.zip` |
| Intel | `Prumo-mac-intel.zip` |

O passo a passo de instalação vem dentro do zip, em `Como instalar.txt`.

Como o app ainda não tem a assinatura paga da Apple, o Mac pede uma liberação na primeira vez: Ajustes do Sistema > Privacidade e Segurança > **Abrir Mesmo Assim**. Com a conta Apple Developer (US$ 99 por ano, a mesma da App Store), dá para assinar e "notarizar" o app, e o aviso some.

## Servidor

O app abre `https://prumo.vanguardsiste.tech`. Se o servidor não responder, aparece um aviso com "Tentar de novo". Para usar outro endereço: menu **Prumo > Endereço do servidor…** (só aceita `https://`, ou `http://localhost` para testar com o servidor rodando no próprio Mac).

Como o app carrega o Prumo direto do servidor, toda atualização do servidor já chega no Mac, sem reinstalar.

## Montar de novo

```bash
bash construir.sh
```

Gera os dois zips em `saida/`. Precisa de `curl`, `unzip`, `zip`, `python3` e do [rcodesign](https://github.com/indygreg/apple-platform-rs) (defina `RCODESIGN=/caminho/rcodesign` se ele não estiver no PATH). Funciona no Linux ou no Mac. O script baixa o Electron oficial, confere o checksum, coloca o Prumo dentro, troca nome, ícone e textos, e assina.

| Quero mudar | Arquivo |
|---|---|
| Endereço padrão, tamanho da janela, menu | `main.js` |
| Tela de "sem conexão" e de endereço | `paginas/` |
| Ícone | `recursos/icone.icns` (gerado de `recursos/icone.png`) |
| Versão | `package.json` |
