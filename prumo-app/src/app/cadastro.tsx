import { router } from 'expo-router';
import { useState } from 'react';
import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { Botao } from '../components/Botao';
import { Fala } from '../components/Fala';
import { Tela } from '../components/Tela';
import { api, ErroApi, type Perfil } from '../lib/api';
import { useSessao } from '../lib/sessao';
import { cor, fonte } from '../lib/tema';

const FES: { valor: NonNullable<Perfil['fe']>; titulo: string }[] = [
  { valor: 'evangelica', titulo: 'Evangélica' },
  { valor: 'catolica', titulo: 'Católica' },
  { valor: 'nenhuma', titulo: 'Prefiro não usar' },
];

export default function Cadastro() {
  const { token, perfil, entrar } = useSessao();
  const [nome, setNome] = useState(perfil?.nome ?? '');
  const [fe, setFe] = useState<Perfil['fe']>(perfil?.fe ?? null);
  const [salvando, setSalvando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  async function salvar() {
    if (!token) return;
    setSalvando(true);
    setErro(null);
    try {
      const p = await api.atualizarEu(token, { nome: nome.trim(), fe: fe ?? 'nenhuma' });
      await entrar(token, p);
      router.replace('/hoje');
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não deu para salvar.');
    } finally {
      setSalvando(false);
    }
  }

  return (
    <Tela rodape={<Botao titulo="Começar" onPress={salvar} carregando={salvando} desativado={nome.trim().length < 2 || !fe} />}>
      <View style={{ marginTop: 16 }}>
        <Fala humor="oi" titulo="Prazer!" texto="Como você quer que eu te chame?" />
      </View>
      <TextInput
        value={nome}
        onChangeText={setNome}
        placeholder="Seu nome"
        placeholderTextColor={cor.suave}
        autoComplete="given-name"
        style={s.entrada}
        maxLength={40}
        accessibilityLabel="Seu nome"
      />
      <Text style={s.titulo}>Quer uma palavra de fé no bom dia?</Text>
      <Text style={s.texto}>Só usamos isso para escolher a mensagem da manhã. Dá para mudar depois.</Text>
      <View style={s.opcoes}>
        {FES.map((f) => (
          <Pressable
            key={f.valor}
            onPress={() => setFe(f.valor)}
            style={[s.opcao, fe === f.valor && s.opcaoMarcada]}
            accessibilityRole="radio"
            accessibilityState={{ selected: fe === f.valor }}
          >
            <Text style={[s.opcaoTexto, fe === f.valor && s.opcaoTextoMarcado]}>{f.titulo}</Text>
          </Pressable>
        ))}
      </View>
      {erro ? <Text style={s.erro}>{erro}</Text> : null}
    </Tela>
  );
}

const s = StyleSheet.create({
  titulo: { color: cor.branco, fontFamily: fonte.titulo, fontSize: 26, marginTop: 16, lineHeight: 31 },
  texto: { color: cor.suave, fontFamily: fonte.texto, fontSize: 15, lineHeight: 22 },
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
  opcoes: { gap: 10 },
  opcao: { borderWidth: 1.5, borderColor: cor.linha, borderRadius: 14, padding: 16, minHeight: 56 },
  opcaoMarcada: { borderColor: cor.rosa, backgroundColor: cor.tintaClara },
  opcaoTexto: { color: cor.gelo, fontFamily: fonte.textoForte, fontSize: 17 },
  opcaoTextoMarcado: { color: cor.branco },
  erro: { color: '#ff8fb6', fontFamily: fonte.textoForte, fontSize: 15 },
});
