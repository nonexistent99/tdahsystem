import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, Text, TextInput, View } from 'react-native';
import { Botao } from '../components/Botao';
import { Fala } from '../components/Fala';
import { Tela } from '../components/Tela';
import { api, ErroApi } from '../lib/api';
import { recomecar } from '../lib/navegacao';
import { useSessao } from '../lib/sessao';
import { cor, fonte } from '../lib/tema';

export default function Codigo() {
  const { telefone, aceito } = useLocalSearchParams<{ telefone: string; aceito: string }>();
  const { entrar } = useSessao();
  const [codigo, setCodigo] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  async function confirmar(valor = codigo) {
    setErro(null);
    setEnviando(true);
    try {
      const r = await api.entrar(telefone ?? '', valor, aceito === '1');
      await entrar(r.token, r.perfil);
      recomecar(r.perfil.cadastro_completo ? '/hoje' : '/cadastro');
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não deu para entrar.');
      setCodigo('');
    } finally {
      setEnviando(false);
    }
  }

  async function reenviar() {
    setErro(null);
    try {
      await api.pedirCodigo(telefone ?? '');
      setAviso('Mandamos um código novo.');
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não deu para reenviar.');
    }
  }

  return (
    <Tela
      rodape={
        <Botao titulo="Entrar" onPress={() => confirmar()} carregando={enviando} desativado={codigo.length !== 6} />
      }
    >
      <View style={{ marginTop: 16 }}>
        <Fala
          humor="feliz"
          titulo="Olha seu WhatsApp"
          texto={`Te mandei um código de 6 números no final ${(telefone ?? '').slice(-4)}.`}
        />
      </View>
      <TextInput
        value={codigo}
        onChangeText={(v) => {
          const d = v.replace(/\D/g, '').slice(0, 6);
          setCodigo(d);
          if (d.length === 6 && !enviando) confirmar(d);
        }}
        keyboardType="number-pad"
        autoComplete="one-time-code"
        textContentType="oneTimeCode"
        autoFocus
        placeholder="000000"
        placeholderTextColor={cor.linha}
        style={s.codigo}
        accessibilityLabel="Código de 6 números"
      />
      {erro ? <Text style={s.erro}>{erro}</Text> : null}
      {aviso && !erro ? <Text style={s.aviso}>{aviso}</Text> : null}
      <Botao titulo="Mandar outro código" variante="fantasma" onPress={reenviar} />
      <Botao titulo="Trocar número" variante="fantasma" onPress={() => router.back()} />
    </Tela>
  );
}

const s = StyleSheet.create({
  codigo: {
    backgroundColor: cor.tintaClara,
    borderColor: cor.linha,
    borderWidth: 1.5,
    borderRadius: 16,
    color: cor.branco,
    fontFamily: fonte.titulo,
    fontSize: 38,
    letterSpacing: 12,
    textAlign: 'center',
    minHeight: 76,
  },
  erro: { color: '#ff8fb6', fontFamily: fonte.textoForte, fontSize: 15 },
  aviso: { color: cor.verdeFeito, fontFamily: fonte.textoForte, fontSize: 15 },
});
