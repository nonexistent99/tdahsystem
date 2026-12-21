"""Todos os textos que o bot manda. A equipe pode editar aqui sem mexer na lógica.

*negrito* e _itálico_ seguem a formatação do WhatsApp.
"""

BOAS_VINDAS = (
    "Fala! Eu sou o {bot}, seu coach de bolso.\n\n"
    "Funciona assim: você me manda um áudio com tudo o que está na sua cabeça, "
    "e eu devolvo o plano do dia com no máximo 3 prioridades. Depois eu te chamo na hora de cada uma.\n\n"
    "Antes de começar: pra montar seu plano eu preciso guardar seu nome, suas tarefas e, se você quiser, sua fé. "
    "Seus áudios são transcritos e apagados na hora, não ficam guardados. "
    "Você pode apagar tudo quando quiser mandando *apagar meus dados*.\n\n"
    "Eu não sou médico nem psicólogo e não substituo tratamento.\n\n"
    "Você aceita?"
)
RECUSOU = "Tranquilo, não guardei nada. Se mudar de ideia, é só mandar um oi."
PEDIR_NOME = "Fechou. Como você quer que eu te chame?"
PEDIR_NOME_TEXTO = "Escreve seu nome pra mim, rapidinho."
PEDIR_FE = (
    "Prazer, {nome}. Última coisa: quer que eu inclua um momento de fé no seu plano? "
    "Se escolher, eu sugiro oração ou leitura do seu jeito."
)
PRONTO = (
    "Tudo certo, {nome}. Agora manda seu primeiro *despejo*: grava um áudio falando tudo o que você "
    "precisa fazer, o que está te travando e como você está se sentindo. Pode ser bagunçado mesmo.\n\n"
    "Manda *menu* pra ver os comandos."
)
MENU = (
    "*Comandos*\n"
    "- Áudio ou texto contando seu dia: monto o plano\n"
    "- *hoje*: ver o plano de hoje\n"
    "- *semana*: ver o que ficou pra semana\n"
    "- *pontos*: seu nível e sua sequência\n"
    "- *parar* / *voltar*: pausar ou voltar os lembretes\n"
    "- *apagar meus dados*: apagar tudo"
)
OI = "Fala, {nome}! Manda um áudio contando o que tem pra hoje que eu monto seu plano."
NAO_ENTENDI_MIDIA = "Por aqui eu entendo áudio e texto. Manda um áudio contando seu dia que eu monto o plano."

RECEBI_AUDIO = "Recebi. Tô ouvindo e montando seu plano..."
RECEBI_TEXTO = "Recebi. Montando seu plano..."
ERRO_AUDIO = "Não consegui ouvir esse áudio direito. Manda de novo ou escreve pra mim?"
ERRO_PLANO = "Deu um problema do meu lado pra montar seu plano. Tenta de novo daqui a alguns minutos."

CRISE = (
    "Parei tudo aqui por um instante, porque o que você falou é sério e importa.\n\n"
    "Você não precisa passar por isso sem ninguém. Liga agora pro *CVV no 188*: é de graça, 24 horas, "
    "e tem gente pronta pra te ouvir. Também dá pra conversar pelo chat em cvv.org.br.\n\n"
    "Se você está em perigo agora, liga *192* (SAMU) ou *190*.\n\n"
    "Se quiser, me conta só como você está agora. Eu continuo aqui."
)

SEM_PLANO_HOJE = "Você ainda não tem plano pra hoje. Manda um áudio contando seu dia."
SEM_SEMANA = "Nada guardado pra semana."
TITULO_HOJE = "*Hoje · {dia}*"
TITULO_SEMANA = "*Esta semana*"
TITULO_DEPOIS = "*Guardado pra depois*"
TE_CHAMO = "Eu te chamo na hora de cada uma."

LEMBRETE = "Hora de: *{titulo}* ({minutos} min)\nPrimeiro passo: {passo}"
RESPONDA_NUMERO = "Responda com o número:"
BOTAO_FIZ = "Fiz"
BOTAO_COMECEI = "Começando"
BOTAO_ADIAR = "Adiar 1h"

FIZ = "Boa! +{pontos} pontos. {status}"
FIZ_JA = "Essa já estava feita."
ESTRELA = "Estrela do dia: você fez todas as prioridades de hoje! +{bonus} pontos."
SUBIU_NIVEL = "Subiu pro *nível {nivel}*!"
FOLGA_USADA = "Você pulou ontem, mas usei sua folga da semana: a sequência continua."
COMECEI = "Isso! Começar é a parte difícil. +{pontos} pontos.\nSó o primeiro passo: {passo}\nQuando terminar, aperta *Fiz*."
ADIEI = "Fechou, te chamo de novo às {hora}."
ADIEI_SEMANA = "Ficou tarde pra hoje. Passei essa pra semana, sem stress."
TAREFA_SUMIU = "Essa tarefa não está mais no seu plano. Manda *hoje* pra ver o plano atual."

STATUS = "Nível {nivel} {barra} {pontos}/{proximo} pts\nSequência: {sequencia} dia(s) · melhor: {melhor} · estrelas: {estrelas}"

BOM_DIA = "Bom dia, {nome}! Bora organizar o dia? Manda um áudio com tudo o que tem na cabeça."
CHECKIN = "Fechando o dia, {nome}. Quais destas você fez? Responde com os números (ex.: *1 3*) ou *nenhuma*.\n\n{lista}"
CHECKIN_NENHUMA = "Tudo bem. Dia ruim não apaga o que você já fez. Amanhã cedo me manda seu despejo e a gente recomeça."
CHECKIN_FEITO = "Marquei {qtd} como feita(s). {status}\nAmanhã cedo me manda seu despejo."

PAUSADO = "Parei os lembretes. Manda *voltar* quando quiser."
VOLTOU = "Lembretes ligados de novo. Bora!"
APAGAR_PERGUNTA = "Isso apaga seu nome, seus pontos e todas as suas tarefas, sem volta. Tem certeza?"
APAGADO = "Pronto, apaguei tudo. Se quiser voltar um dia, é só mandar um oi."
APAGAR_CANCELADO = "Beleza, não apaguei nada."

CODIGO_APP = "Seu código para entrar no app do {bot}: *{codigo}*\nVale por 10 minutos. Se não foi você que pediu, é só ignorar."

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
