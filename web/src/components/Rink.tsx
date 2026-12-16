import { heightFor, toSvg } from "@/lib/shotmap";

/** A plain NHL rink drawn in rink feet scaled to `width` px. */
export default function Rink({ width }: { width: number }) {
  const k = width / 200;
  const h = heightFor(width);
  const p = (x: number, y: number) => toSvg(x, y, width);
  const vline = (x: number, cls: string) => {
    const a = p(x, 42.5);
    return <line className={cls} x1={a.cx} x2={a.cx} y1={0} y2={h} />;
  };
  const circle = (x: number, y: number, r: number, cls: string) => {
    const c = p(x, y);
    return <circle className={cls} cx={c.cx} cy={c.cy} r={r * k} />;
  };
  const crease = (side: 1 | -1) => {
    const top = p(side * 89, 4);
    const bottom = p(side * 89, -4);
    return (
      <path
        className="crease"
        d={`M ${top.cx} ${top.cy} A ${6 * k} ${6 * k} 0 0 ${side === 1 ? 0 : 1} ${bottom.cx} ${bottom.cy} Z`}
      />
    );
  };
  const net = (side: 1 | -1) => {
    const a = p(side * 89, 3);
    return <rect className="net" x={side === 1 ? a.cx : a.cx - 3.3 * k} y={a.cy} width={3.3 * k} height={6 * k} />;
  };
  return (
    <g className="rink">
      <rect className="boards" x={0} y={0} width={width} height={h} rx={28 * k} />
      {vline(0, "red-line")}
      {vline(-25, "blue-line")}
      {vline(25, "blue-line")}
      {vline(-89, "goal-line")}
      {vline(89, "goal-line")}
      {circle(0, 0, 15, "faceoff")}
      {[-69, 69].flatMap((x) => [22, -22].map((y) => <g key={`${x},${y}`}>{circle(x, y, 15, "faceoff")}</g>))}
      {crease(1)}
      {crease(-1)}
      {net(1)}
      {net(-1)}
    </g>
  );
}
