import { useEffect, useId, useState } from 'react';
import { Animated, Easing, View, type ViewStyle } from 'react-native';
import Svg, { Circle, ClipPath, Defs, Ellipse, G, LinearGradient, Path, RadialGradient, Rect, Stop } from 'react-native-svg';
import { cor } from '../lib/tema';

// O Prumo em pessoa: quem acompanha o dia. Desenhado em vetor, então fica nítido em qualquer tamanho.
export type Humor = 'oi' | 'feliz' | 'ouvindo' | 'pensando' | 'comemorando' | 'acolhendo';

const PELE = '#b97a55';
const PELE_SOMBRA = '#9a5f40';
const CABELO = '#2a1b15';
const CABELO_LUZ = '#4a3127';
const OLHO = '#1c120e';
const BOCA = '#6b2b23';
const AMARELO = '#ffd166';

type Props = {
  humor?: Humor;
  tamanho?: number;
  fundo?: boolean;
  animar?: boolean;
  estilo?: ViewStyle;
};

export function Avatar({ humor = 'feliz', tamanho = 160, fundo = true, animar = true, estilo }: Props) {
  // Cada desenho precisa de nomes próprios para os degradês, senão um avatar escondido apaga o outro.
  const id = useId().replace(/[^a-zA-Z0-9]/g, '');
  const piscando = usePiscar(animar && humor !== 'comemorando' && humor !== 'acolhendo');
  const [sobe] = useState(() => new Animated.Value(0));

  useEffect(() => {
    if (!animar) return;
    const rapido = humor === 'comemorando';
    const laco = Animated.loop(
      Animated.sequence([
        Animated.timing(sobe, { toValue: 1, duration: rapido ? 380 : 1800, easing: Easing.inOut(Easing.sin), useNativeDriver: true }),
        Animated.timing(sobe, { toValue: 0, duration: rapido ? 380 : 1800, easing: Easing.inOut(Easing.sin), useNativeDriver: true }),
      ]),
    );
    laco.start();
    return () => laco.stop();
  }, [animar, humor, sobe]);

  const y = sobe.interpolate({ inputRange: [0, 1], outputRange: [0, humor === 'comemorando' ? -6 : -3] });
  const inclinacao = humor === 'ouvindo' ? -5 : humor === 'pensando' ? 4 : 0;

  return (
    <View style={[{ width: tamanho, height: tamanho }, estilo]} accessibilityRole="image" accessibilityLabel={ROTULO[humor]}>
      <Animated.View style={{ flex: 1, transform: [{ translateY: y }] }}>
        <Svg width="100%" height="100%" viewBox="0 0 200 200">
          <Defs>
            <ClipPath id={`recorte${id}`}>
              <Circle cx="100" cy="100" r="96" />
            </ClipPath>
            <RadialGradient id={`fundo${id}`} cx="50%" cy="38%" r="65%">
              <Stop offset="0" stopColor="#ffffff" />
              <Stop offset="1" stopColor={cor.gelo} />
            </RadialGradient>
            <LinearGradient id={`moletom${id}`} x1="0" y1="0" x2="0" y2="1">
              <Stop offset="0" stopColor="#ff4b90" />
              <Stop offset="1" stopColor={cor.rosaEscuro} />
            </LinearGradient>
            <RadialGradient id={`rosto${id}`} cx="45%" cy="40%" r="70%">
              <Stop offset="0" stopColor="#c8895f" />
              <Stop offset="1" stopColor={PELE} />
            </RadialGradient>
          </Defs>

          {fundo ? (
            <>
              <Circle cx="100" cy="100" r="98" fill={cor.rosa} opacity={0.25} />
              <Circle cx="100" cy="100" r="96" fill={`url(#fundo${id})`} />
            </>
          ) : null}

          <G clipPath={fundo ? `url(#recorte${id})` : undefined}>
            <Corpo humor={humor} id={id} />
            <G transform={`rotate(${inclinacao} 100 150)`}>
              <Cabeca humor={humor} piscando={piscando} id={id} />
            </G>
            <Bracos humor={humor} id={id} />
          </G>

          <Enfeites humor={humor} />
        </Svg>
      </Animated.View>
    </View>
  );
}

const ROTULO: Record<Humor, string> = {
  oi: 'Prumo acenando',
  feliz: 'Prumo sorrindo',
  ouvindo: 'Prumo ouvindo com atenção',
  pensando: 'Prumo pensando',
  comemorando: 'Prumo comemorando',
  acolhendo: 'Prumo com a mão no coração',
};

function usePiscar(ligado: boolean) {
  const [fechado, setFechado] = useState(false);
  useEffect(() => {
    if (!ligado) return;
    let fechar: ReturnType<typeof setTimeout>;
    const id = setInterval(() => {
      setFechado(true);
      fechar = setTimeout(() => setFechado(false), 140);
    }, 3600);
    return () => {
      clearInterval(id);
      clearTimeout(fechar);
    };
  }, [ligado]);
  return fechado;
}

function Corpo({ id }: { humor: Humor; id: string }) {
  return (
    <G>
      {/* pescoço */}
      <Rect x="87" y="122" width="26" height="32" rx="11" fill={PELE_SOMBRA} />
      {/* moletom */}
      <Path d="M24 206 C26 166 56 148 100 148 C144 148 174 166 176 206 Z" fill={`url(#moletom${id})`} />
      {/* capuz atrás do pescoço */}
      <Path d="M66 152 C74 140 88 136 100 136 C112 136 126 140 134 152 C124 166 112 170 100 170 C88 170 76 166 66 152 Z" fill={cor.rosaEscuro} />
      <Path d="M80 150 C86 144 94 142 100 142 C106 142 114 144 120 150 C114 158 107 161 100 161 C93 161 86 158 80 150 Z" fill={PELE_SOMBRA} />
      {/* cordões */}
      <Path d="M90 162 L87 186" stroke="#ffffff" strokeWidth="2.6" strokeLinecap="round" />
      <Path d="M110 162 L113 186" stroke="#ffffff" strokeWidth="2.6" strokeLinecap="round" />
      <Rect x="84.5" y="185" width="5" height="7" rx="2" fill={cor.gelo} />
      <Rect x="110.5" y="185" width="5" height="7" rx="2" fill={cor.gelo} />
      {/* broche com o prumo */}
      <Circle cx="140" cy="178" r="9" fill={cor.tinta} />
      <Path d="M140 171 L140 174" stroke={cor.gelo} strokeWidth="1.4" strokeLinecap="round" />
      <Path d="M140 174 L144 179 Q144.5 184 140 186 Q135.5 184 136 179 Z" fill={AMARELO} />
    </G>
  );
}

function Cabeca({ humor, piscando, id }: { humor: Humor; piscando: boolean; id: string }) {
  return (
    <G>
      {/* cabelo de trás: cachos */}
      <G fill={CABELO}>
        <Circle cx="100" cy="64" r="40" />
        <Circle cx="64" cy="70" r="22" />
        <Circle cx="136" cy="70" r="22" />
        <Circle cx="58" cy="92" r="16" />
        <Circle cx="142" cy="92" r="16" />
        <Circle cx="78" cy="40" r="18" />
        <Circle cx="122" cy="40" r="18" />
        <Circle cx="100" cy="30" r="18" />
      </G>
      <G fill={CABELO_LUZ}>
        <Circle cx="84" cy="36" r="5" />
        <Circle cx="112" cy="30" r="4" />
        <Circle cx="132" cy="48" r="4.5" />
        <Circle cx="62" cy="62" r="4" />
        <Circle cx="146" cy="76" r="3.5" />
      </G>

      {/* orelhas */}
      <Ellipse cx="59" cy="100" rx="8" ry="11" fill={PELE_SOMBRA} />
      <Ellipse cx="141" cy="100" rx="8" ry="11" fill={PELE_SOMBRA} />
      <Ellipse cx="60" cy="100" rx="4" ry="6" fill={PELE} />
      <Ellipse cx="140" cy="100" rx="4" ry="6" fill={PELE} />

      {/* rosto */}
      <Ellipse cx="100" cy="97" rx="41" ry="45" fill={`url(#rosto${id})`} />

      <Path d="M62 78 Q100 58 138 78 Q100 70 62 78 Z" fill={PELE_SOMBRA} opacity={0.5} />
      {/* franja de cachos */}
      <G fill={CABELO}>
        <Circle cx="68" cy="66" r="12" />
        <Circle cx="84" cy="58" r="13" />
        <Circle cx="100" cy="56" r="13" />
        <Circle cx="116" cy="58" r="13" />
        <Circle cx="132" cy="66" r="12" />
        <Circle cx="62" cy="80" r="8" />
        <Circle cx="138" cy="80" r="8" />
      </G>
      <G fill={CABELO_LUZ}>
        <Circle cx="80" cy="54" r="3.5" />
        <Circle cx="104" cy="51" r="3.5" />
        <Circle cx="126" cy="58" r="3" />
      </G>

      {/* bochechas */}
      <Circle cx="76" cy="112" r="7.5" fill="#e77d86" opacity={humor === 'comemorando' ? 0.6 : 0.38} />
      <Circle cx="124" cy="112" r="7.5" fill="#e77d86" opacity={humor === 'comemorando' ? 0.6 : 0.38} />

      <Sobrancelhas humor={humor} />
      <Olhos humor={humor} piscando={piscando} />

      {/* nariz */}
      <Path d="M99 99 Q97 106 101 107 Q104 107 105 105" stroke={PELE_SOMBRA} strokeWidth="2.4" fill="none" strokeLinecap="round" />

      <Boca humor={humor} />
    </G>
  );
}

function Sobrancelhas({ humor }: { humor: Humor }) {
  const traco = { stroke: CABELO, strokeWidth: 4, strokeLinecap: 'round' as const, fill: 'none' };
  if (humor === 'pensando') {
    return (
      <G>
        <Path d="M73 80 Q81 77 89 80" {...traco} />
        <Path d="M111 75 Q119 71 127 75" {...traco} />
      </G>
    );
  }
  if (humor === 'acolhendo') {
    return (
      <G>
        <Path d="M73 82 Q81 78 89 80" {...traco} />
        <Path d="M111 80 Q119 78 127 82" {...traco} />
      </G>
    );
  }
  const alto = humor === 'comemorando' || humor === 'oi' ? -3 : 0;
  return (
    <G>
      <Path d={`M73 ${81 + alto} Q81 ${76 + alto} 89 ${79 + alto}`} {...traco} />
      <Path d={`M111 ${79 + alto} Q119 ${76 + alto} 127 ${81 + alto}`} {...traco} />
    </G>
  );
}

function Olhos({ humor, piscando }: { humor: Humor; piscando: boolean }) {
  const linha = { stroke: OLHO, strokeWidth: 3.4, strokeLinecap: 'round' as const, fill: 'none' };
  if (humor === 'comemorando') {
    return (
      <G>
        <Path d="M75 96 Q81 88 87 96" {...linha} />
        <Path d="M113 96 Q119 88 125 96" {...linha} />
      </G>
    );
  }
  if (humor === 'acolhendo') {
    return (
      <G>
        <Path d="M75 94 Q81 99 87 94" {...linha} />
        <Path d="M113 94 Q119 99 125 94" {...linha} />
      </G>
    );
  }
  if (piscando) {
    return (
      <G>
        <Path d="M75 95 Q81 97 87 95" {...linha} />
        <Path d="M113 95 Q119 97 125 95" {...linha} />
      </G>
    );
  }
  // pensando: olha para cima e para o lado
  const dx = humor === 'pensando' ? 3 : 0;
  const dy = humor === 'pensando' ? -3 : 0;
  return (
    <G>
      <Ellipse cx="81" cy="94" rx="7.5" ry="8.5" fill="#ffffff" />
      <Ellipse cx="119" cy="94" rx="7.5" ry="8.5" fill="#ffffff" />
      <Circle cx={81 + dx} cy={95 + dy} r="5.4" fill={OLHO} />
      <Circle cx={119 + dx} cy={95 + dy} r="5.4" fill={OLHO} />
      <Circle cx={79 + dx} cy={92.5 + dy} r="1.9" fill="#ffffff" />
      <Circle cx={117 + dx} cy={92.5 + dy} r="1.9" fill="#ffffff" />
    </G>
  );
}

function Boca({ humor }: { humor: Humor }) {
  if (humor === 'comemorando' || humor === 'oi') {
    return (
      <G>
        <Path d="M84 114 Q100 136 116 114 Q100 119 84 114 Z" fill={BOCA} />
        <Path d="M87 115.5 Q100 120 113 115.5 L112 118 Q100 122 88 118 Z" fill="#ffffff" />
        <Path d="M93 126 Q100 122 107 126 Q100 130 93 126 Z" fill="#e0606c" />
      </G>
    );
  }
  if (humor === 'pensando') {
    return <Path d="M92 119 Q99 116 108 118" stroke={BOCA} strokeWidth="3.2" strokeLinecap="round" fill="none" />;
  }
  if (humor === 'ouvindo') {
    return <Path d="M90 116 Q100 123 110 116" stroke={BOCA} strokeWidth="3.2" strokeLinecap="round" fill="none" />;
  }
  if (humor === 'acolhendo') {
    return <Path d="M91 117 Q100 122 109 117" stroke={BOCA} strokeWidth="3.2" strokeLinecap="round" fill="none" />;
  }
  return <Path d="M86 114 Q100 128 114 114" stroke={BOCA} strokeWidth="3.4" strokeLinecap="round" fill="none" />;
}

// Mão fechada (no queixo, no peito).
function Punho({ x, y, giro = 0 }: { x: number; y: number; giro?: number }) {
  return (
    <G transform={`rotate(${giro} ${x} ${y})`}>
      <Ellipse cx={x} cy={y} rx="11" ry="12.5" fill={PELE} />
      <Ellipse cx={x - 9} cy={y + 3} rx="4" ry="6" fill={PELE} transform={`rotate(-30 ${x - 9} ${y + 3})`} />
      <Path d={`M${x - 4} ${y - 9} L${x - 4} ${y - 3} M${x + 1} ${y - 11} L${x + 1} ${y - 4} M${x + 6} ${y - 9} L${x + 6} ${y - 3}`} stroke={PELE_SOMBRA} strokeWidth="1.6" strokeLinecap="round" />
    </G>
  );
}

// Mão aberta, palma para a frente. lado = 1 para a mão do lado direito da imagem.
function MaoAberta({ x, y, giro = 0, lado = 1 }: { x: number; y: number; giro?: number; lado?: 1 | -1 }) {
  const dedos = [
    { dx: -8.2, alto: 12 },
    { dx: -2.8, alto: 15 },
    { dx: 2.6, alto: 14.5 },
    { dx: 8, alto: 11.5 },
  ];
  return (
    <G transform={`rotate(${giro} ${x} ${y})`}>
      {dedos.map((d, i) => (
        <Rect key={i} x={x + d.dx * lado - 2.8} y={y - 6 - d.alto} width="5.6" height={d.alto + 6} rx="2.8" fill={PELE} />
      ))}
      <Ellipse cx={x} cy={y} rx="11" ry="10.5" fill={PELE} />
      <Ellipse cx={x - 11 * lado} cy={y + 1} rx="4" ry="7.5" fill={PELE} transform={`rotate(${-38 * lado} ${x - 11 * lado} ${y + 1})`} />
      <Path d={`M${x - 5 * lado} ${y + 2} Q${x} ${y + 5} ${x + 6 * lado} ${y + 1}`} stroke={PELE_SOMBRA} strokeWidth="1.4" strokeLinecap="round" fill="none" />
    </G>
  );
}

function Manga({ d, id }: { d: string; id: string }) {
  return <Path d={d} stroke={`url(#moletom${id})`} strokeWidth="20" strokeLinecap="round" fill="none" />;
}

function Bracos({ humor, id }: { humor: Humor; id: string }) {
  if (humor === 'oi') {
    return (
      <G>
        <Manga id={id} d="M158 186 Q170 160 168 128" />
        <Rect x="158" y="120" width="20" height="8" rx="4" fill={cor.rosaEscuro} />
        <MaoAberta x={168} y={108} giro={16} />
      </G>
    );
  }
  if (humor === 'comemorando') {
    return (
      <G>
        <Manga id={id} d="M42 186 Q30 150 34 116" />
        <Manga id={id} d="M158 186 Q170 150 166 116" />
        <MaoAberta x={34} y={100} giro={-14} lado={-1} />
        <MaoAberta x={166} y={100} giro={14} />
      </G>
    );
  }
  if (humor === 'pensando') {
    return (
      <G>
        <Manga id={id} d="M150 204 Q140 168 124 150" />
        <Punho x={118} y={140} giro={-35} />
      </G>
    );
  }
  if (humor === 'acolhendo') {
    return (
      <G>
        <Manga id={id} d="M58 206 Q74 186 100 176" />
        <MaoAberta x={112} y={172} giro={62} />
      </G>
    );
  }
  return null;
}

function Enfeites({ humor }: { humor: Humor }) {
  if (humor === 'comemorando') {
    return (
      <G>
        <Estrela x={28} y={42} r={9} fill={AMARELO} />
        <Estrela x={172} y={46} r={7} fill={AMARELO} />
        <Estrela x={150} y={18} r={5} fill={cor.rosa} />
        <Rect x="52" y="20" width="6" height="11" rx="2" fill={cor.rosa} transform="rotate(25 55 25)" />
        <Rect x="132" y="12" width="6" height="11" rx="2" fill={cor.verdeFeito} transform="rotate(-30 135 17)" />
        <Circle cx="40" cy="70" r="3.5" fill={cor.verdeFeito} />
        <Circle cx="182" cy="80" r="3" fill={cor.rosa} />
        <Circle cx="18" cy="96" r="2.5" fill={AMARELO} />
      </G>
    );
  }
  if (humor === 'pensando') {
    return (
      <G fill={cor.branco} stroke={cor.linha} strokeWidth="1.5">
        <Circle cx="152" cy="50" r="4" />
        <Circle cx="164" cy="36" r="6" />
        <Circle cx="178" cy="20" r="8.5" />
      </G>
    );
  }
  if (humor === 'ouvindo') {
    return (
      <G stroke={cor.rosa} strokeWidth="3.5" strokeLinecap="round" fill="none">
        <Path d="M40 84 Q32 100 40 116" />
        <Path d="M28 76 Q16 100 28 124" opacity={0.6} />
        <Path d="M16 68 Q2 100 16 132" opacity={0.3} />
      </G>
    );
  }
  if (humor === 'acolhendo') {
    return <Path d="M164 40 C164 33 174 31 176 38 C178 31 188 33 188 40 C188 48 176 54 176 54 C176 54 164 48 164 40 Z" fill={cor.rosa} opacity={0.85} />;
  }
  if (humor === 'oi') {
    return (
      <G stroke={cor.rosa} strokeWidth="3" strokeLinecap="round">
        <Path d="M184 92 L192 88" />
        <Path d="M186 106 L194 106" />
      </G>
    );
  }
  return null;
}

function Estrela({ x, y, r, fill }: { x: number; y: number; r: number; fill: string }) {
  const pontos: string[] = [];
  for (let i = 0; i < 10; i++) {
    const raio = i % 2 === 0 ? r : r * 0.45;
    const ang = (Math.PI / 5) * i - Math.PI / 2;
    pontos.push(`${(x + raio * Math.cos(ang)).toFixed(1)} ${(y + raio * Math.sin(ang)).toFixed(1)}`);
  }
  return <Path d={`M${pontos.join(' L')} Z`} fill={fill} />;
}
