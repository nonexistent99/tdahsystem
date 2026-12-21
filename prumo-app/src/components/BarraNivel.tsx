import { StyleSheet, Text, View } from 'react-native';
import type { Perfil } from '../lib/api';
import { cor, fonte } from '../lib/tema';

export function BarraNivel({ perfil }: { perfil: Perfil }) {
  const total = Math.max(1, perfil.nivel_fim - perfil.nivel_inicio);
  const feito = Math.min(1, Math.max(0, (perfil.pontos - perfil.nivel_inicio) / total));
  return (
    <View style={s.caixa} accessibilityLabel={`Nível ${perfil.nivel}, ${perfil.pontos} de ${perfil.nivel_fim} pontos`}>
      <View style={s.linha}>
        <Text style={s.nivel}>Nível {perfil.nivel}</Text>
        <Text style={s.pontos}>
          {perfil.pontos} / {perfil.nivel_fim} pts
        </Text>
      </View>
      <View style={s.trilho}>
        <View style={[s.cheio, { width: `${feito * 100}%` }]} />
      </View>
      <View style={s.numeros}>
        <Numero valor={perfil.sequencia} rotulo={perfil.sequencia === 1 ? 'dia seguido' : 'dias seguidos'} />
        <Numero valor={perfil.estrelas} rotulo={perfil.estrelas === 1 ? 'estrela' : 'estrelas'} />
        <Numero valor={perfil.melhor_sequencia} rotulo="melhor sequência" />
      </View>
    </View>
  );
}

function Numero({ valor, rotulo }: { valor: number; rotulo: string }) {
  return (
    <View style={s.numero}>
      <Text style={s.valor}>{valor}</Text>
      <Text style={s.rotulo}>{rotulo}</Text>
    </View>
  );
}

const s = StyleSheet.create({
  caixa: { gap: 10 },
  linha: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline' },
  nivel: { color: cor.branco, fontFamily: fonte.titulo, fontSize: 28 },
  pontos: { color: cor.suave, fontFamily: fonte.textoForte, fontSize: 15 },
  trilho: { height: 12, borderRadius: 8, backgroundColor: cor.linha, overflow: 'hidden' },
  cheio: { height: '100%', backgroundColor: cor.rosa, borderRadius: 8 },
  numeros: { flexDirection: 'row', gap: 10, marginTop: 4 },
  numero: { flex: 1, backgroundColor: cor.tintaClara, borderRadius: 12, padding: 12 },
  valor: { color: cor.branco, fontFamily: fonte.titulo, fontSize: 24 },
  rotulo: { color: cor.suave, fontFamily: fonte.texto, fontSize: 13 },
});
