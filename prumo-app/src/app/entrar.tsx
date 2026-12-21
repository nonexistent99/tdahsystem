import { router } from 'expo-router';
import { useState } from 'react';
import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { Avatar } from '../components/Avatar';
import { Botao } from '../components/Botao';
import { Tela } from '../components/Tela';
import { api, ErroApi } from '../lib/api';
import { cor, fonte } from '../lib/tema';

export default function Entrar() {
  const [telefone, setTelefone] = useState('');
  const [aceito, setAceito] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const digitos = telefone.replace(/\D/g, '');

  async function pedir() {
    setErro(null);
    setEnviando(true);
    try {
      await api.pedirCodigo(digitos);
      router.push({ pathname: '/codigo', params: { telefone: digitos, aceito: aceito ? '1' : '0' } });
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não deu para mandar o código.');
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Tela
      rodape={
        <Botao
          titulo="Receber código no WhatsApp"
          onPress={pedir}
          carregando={enviando}
          desativado={digitos.length < 10 || !aceito}
        />
      }
    >
      <View style={s.marca}>
        <Avatar humor="oi" tamanho={150} />
        <View style={s.balao}>
          <Text style={s.logo}>Oi! Eu sou o Prumo.</Text>
          <Text style={s.slogan}>Você despeja a cabeça, eu te devolvo 3 coisas para fazer hoje. E fico do seu lado até elas saírem.</Text>
        </View>
      </View>

      <View style={s.passos}>
        <Passo n="1" texto="Grava um áudio com tudo que está na sua cabeça." />
        <Passo n="2" texto="O Prumo separa o que é para hoje, para a semana e para depois." />
        <Passo n="3" texto="Você recebe lembretes e ganha pontos por começar." />
      </View>

      <View style={s.campo}>
        <Text style={s.rotulo}>Seu WhatsApp com DDD</Text>
        <TextInput
          value={telefone}
          onChangeText={setTelefone}
          placeholder="(11) 91234-5678"
          placeholderTextColor={cor.suave}
          keyboardType="phone-pad"
          autoComplete="tel"
          textContentType="telephoneNumber"
          style={s.entrada}
          accessibilityLabel="Seu WhatsApp com DDD"
          maxLength={20}
        />
        <Text style={s.dica}>O código chega no WhatsApp. É o mesmo número que você usa com o bot.</Text>
      </View>

      <Pressable
        onPress={() => setAceito(!aceito)}
        style={s.termos}
        accessibilityRole="checkbox"
        accessibilityState={{ checked: aceito }}
      >
        <View style={[s.caixa, aceito && s.caixaMarcada]}>{aceito ? <Text style={s.visto}>✓</Text> : null}</View>
        <Text style={s.termosTexto}>
          Aceito que o Prumo guarde meu número, nome e o que eu contar para montar meu plano. Posso apagar tudo quando
          quiser em Ajustes.
        </Text>
      </Pressable>

      {erro ? <Text style={s.erro}>{erro}</Text> : null}
    </Tela>
  );
}

function Passo({ n, texto }: { n: string; texto: string }) {
  return (
    <View style={s.passo}>
      <Text style={s.passoN}>{n}</Text>
      <Text style={s.passoTexto}>{texto}</Text>
    </View>
  );
}

const s = StyleSheet.create({
  marca: { marginTop: 12, gap: 14, alignItems: 'center' },
  balao: { backgroundColor: cor.gelo, borderRadius: 20, padding: 16, gap: 6, alignSelf: 'stretch' },
  logo: { color: cor.tinta, fontFamily: fonte.titulo, fontSize: 26 },
  slogan: { color: '#24414d', fontFamily: fonte.texto, fontSize: 16, lineHeight: 23 },
  passos: { gap: 10, marginVertical: 8 },
  passo: { flexDirection: 'row', gap: 12, alignItems: 'flex-start' },
  passoN: {
    color: cor.tinta,
    backgroundColor: cor.rosa,
    width: 26,
    height: 26,
    borderRadius: 13,
    textAlign: 'center',
    lineHeight: 26,
    fontFamily: fonte.titulo,
    overflow: 'hidden',
  },
  passoTexto: { flex: 1, color: cor.suave, fontFamily: fonte.texto, fontSize: 15, lineHeight: 22 },
  campo: { gap: 6 },
  rotulo: { color: cor.gelo, fontFamily: fonte.textoForte, fontSize: 15 },
  entrada: {
    backgroundColor: cor.tintaClara,
    borderColor: cor.linha,
    borderWidth: 1.5,
    borderRadius: 14,
    color: cor.branco,
    fontFamily: fonte.textoForte,
    fontSize: 20,
    paddingHorizontal: 16,
    minHeight: 56,
  },
  dica: { color: cor.suave, fontFamily: fonte.texto, fontSize: 13 },
  termos: { flexDirection: 'row', gap: 12, alignItems: 'flex-start' },
  caixa: {
    width: 26,
    height: 26,
    borderRadius: 7,
    borderWidth: 2,
    borderColor: cor.suave,
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 2,
  },
  caixaMarcada: { backgroundColor: cor.rosa, borderColor: cor.rosa },
  visto: { color: cor.branco, fontFamily: fonte.titulo, fontSize: 16 },
  termosTexto: { flex: 1, color: cor.suave, fontFamily: fonte.texto, fontSize: 14, lineHeight: 20 },
  erro: { color: '#ff8fb6', fontFamily: fonte.textoForte, fontSize: 15 },
});
