import { router } from 'expo-router';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { Tela } from '../components/Tela';
import type { Tarefa } from '../lib/api';
import { useSessao } from '../lib/sessao';
import { areaNome, cor, fonte } from '../lib/tema';

export default function Semana() {
  const { plano } = useSessao();
  if (!plano) return null;
  return (
    <Tela>
      <Pressable onPress={() => router.back()} accessibilityRole="button" style={{ paddingVertical: 8 }}>
        <Text style={s.voltar}>← Hoje</Text>
      </Pressable>
      <Lista titulo="Esta semana" vazio="Nada para a semana." tarefas={plano.semana} />
      <Lista titulo="Depois" vazio="Nada guardado para depois." tarefas={plano.depois} />
      <Text style={s.dica}>Cada manhã eu puxo até 3 coisas daqui para o seu dia. Para mudar, é só despejar de novo.</Text>
    </Tela>
  );
}

function Lista({ titulo, vazio, tarefas }: { titulo: string; vazio: string; tarefas: Tarefa[] }) {
  return (
    <View style={s.lista}>
      <Text style={s.titulo}>{titulo}</Text>
      {tarefas.length === 0 ? <Text style={s.dica}>{vazio}</Text> : null}
      {tarefas.map((t) => (
        <View key={t.id} style={s.item}>
          <Text style={s.itemTitulo}>{t.titulo}</Text>
          <Text style={s.itemInfo}>
            {areaNome[t.area] ?? t.area} · {t.minutos} min
          </Text>
        </View>
      ))}
    </View>
  );
}

const s = StyleSheet.create({
  voltar: { color: cor.gelo, fontFamily: fonte.textoForte, fontSize: 16 },
  lista: { gap: 10 },
  titulo: { color: cor.branco, fontFamily: fonte.titulo, fontSize: 26, marginTop: 8 },
  item: { backgroundColor: cor.tintaClara, borderRadius: 14, padding: 16, gap: 4 },
  itemTitulo: { color: cor.branco, fontFamily: fonte.tituloMedio, fontSize: 18 },
  itemInfo: { color: cor.suave, fontFamily: fonte.texto, fontSize: 14 },
  dica: { color: cor.suave, fontFamily: fonte.texto, fontSize: 15, lineHeight: 22 },
});
