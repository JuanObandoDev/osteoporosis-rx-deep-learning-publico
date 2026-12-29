// Ilustraciones propias en estilo radiografía: borde brillante (cortical) y centro translucido.

export function Rodilla() {
  return (
    <svg className="hueso" viewBox="0 0 200 260" aria-hidden="true">
      <path d="M72 0 L128 0 L132 78 C134 98 160 100 158 124 C156 142 128 140 112 132 C104 128 96 128 88 132 C72 140 44 142 42 124 C40 100 66 98 68 78 Z" />
      <ellipse cx="100" cy="108" rx="20" ry="25" className="hueso-tenue" />
      <path d="M46 156 C62 146 88 150 100 154 C112 150 138 146 154 156 C162 176 136 188 130 206 L126 260 L80 260 L72 206 C64 188 38 176 46 156 Z" />
      <path
        d="M150 196 C160 196 162 206 158 214 L152 260 L142 260 L144 214 C142 206 142 196 150 196 Z"
        className="hueso-tenue"
      />
    </svg>
  );
}

export function Cadera() {
  return (
    <svg className="hueso" viewBox="0 0 200 260" aria-hidden="true">
      <path d="M30 20 C70 0 130 20 140 60 C146 86 150 100 132 112 C112 124 96 122 84 138 C74 152 50 152 44 128 C38 100 12 60 30 20 Z" />
      <path
        fillRule="evenodd"
        className="hueso-tenue"
        d="M62 150 C80 140 110 150 116 176 C120 200 96 216 74 206 C52 196 48 162 62 150 Z M78 168 C70 176 72 192 84 194 C98 194 102 176 94 168 C90 162 82 162 78 168 Z"
      />
      <path d="M100 118 C100 92 136 86 144 110 L172 130 C188 142 188 166 172 176 L162 260 L124 260 L128 190 C128 170 112 150 100 118 Z" />
    </svg>
  );
}

const DIENTES = Array.from({ length: 11 }, (_, i) => {
  const x = 76 + i * 10.8;
  const centro = (x + 4 - 130) / 58;
  return { x, y: 64 + 10 * (1 - centro * centro), giro: centro * 12 };
});

export function Mandibula() {
  return (
    <svg className="hueso" viewBox="0 0 260 260" aria-hidden="true">
      <g transform="translate(0 30)">
        <path d="M20 24 C26 8 52 10 56 30 C60 54 62 70 76 82 C100 96 160 96 184 82 C198 70 200 54 204 30 C208 10 234 8 240 24 C246 70 236 120 206 154 C176 186 84 186 54 154 C24 120 14 70 20 24 Z" />
        {DIENTES.map(({ x, y, giro }) => (
          <rect
            key={x}
            x={x}
            y={y}
            width="8.4"
            height="26"
            rx="3.5"
            className="hueso-diente"
            transform={`rotate(${giro} ${x + 4} ${y + 26})`}
          />
        ))}
      </g>
    </svg>
  );
}

// Marca: una placa de radiografía con un hueso y un punto de calor en una epífisis.
// Sin degradados con id: el mismo icono aparece dos veces (barra del celular y lateral) y un id repetido
// dentro de un elemento oculto deja al otro sin relleno.
export function Marca() {
  return (
    <svg className="marca-icono" viewBox="0 0 32 32" aria-hidden="true">
      <rect x="1" y="1" width="30" height="30" rx="8" className="marca-placa" />
      <g transform="rotate(-45 16 16)" className="marca-hueso">
        <rect x="9" y="14" width="14" height="4" rx="1.6" />
        <circle cx="8.4" cy="13.2" r="3.1" />
        <circle cx="8.4" cy="18.8" r="3.1" />
        <circle cx="23.6" cy="13.2" r="3.1" />
        <circle cx="23.6" cy="18.8" r="3.1" />
      </g>
      <circle cx="21.6" cy="10.4" r="4.6" className="marca-calor-halo" />
      <circle cx="21.6" cy="10.4" r="2.2" className="marca-calor" />
    </svg>
  );
}
