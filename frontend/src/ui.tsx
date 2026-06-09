// 재사용 시각 부품
import type { ReactNode } from "react";

export function PhoneFrame({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="phone">
      <div className="phone__header">🧴 LBC · {title}</div>
      <div className="phone__body">{children}</div>
    </div>
  );
}

// 등급 → 막대 채움 비율·색상
const SEVERITY = ["양호", "경도", "중등도", "중증"];
const MOISTURE = ["충분", "보통", "낮음"];

function gradeLevel(grade: string): { ratio: number; color: string } {
  let idx = SEVERITY.indexOf(grade);
  let max = SEVERITY.length;
  if (idx < 0) {
    idx = MOISTURE.indexOf(grade);
    max = MOISTURE.length;
  }
  if (idx < 0) return { ratio: 0.5, color: "#9aa5b5" };
  const ratio = (idx + 1) / max;
  const color = ratio <= 0.33 ? "#2ecc71" : ratio <= 0.66 ? "#e8a020" : "#e6553b";
  return { ratio, color };
}

export function GradeBar({ name, display }: { name: string; display: string }) {
  // display 예: "중등도(추정)" → grade="중등도"
  const grade = display.replace("(추정)", "");
  const isMoist = MOISTURE.includes(grade);
  const scale = isMoist ? MOISTURE : SEVERITY;
  const idx = scale.indexOf(grade); // 채울 칸 수 - 1
  const filled = idx < 0 ? 0 : idx + 1;
  const { color } = gradeLevel(grade);

  return (
    <div className="grade">
      <span className="grade__name">{name}</span>
      <span className="segs">
        {scale.map((_, i) => (
          <span
            key={i}
            className="seg"
            style={{ background: i < filled ? color : "#e7ebf2" }}
          />
        ))}
      </span>
      <span className="grade__label">{display}</span>
    </div>
  );
}

export function Tag({ kind, children }: { kind: string; children: ReactNode }) {
  return <span className={`tag tag--${kind}`}>{children}</span>;
}

// 귀엽고 중성적인 캐릭터(SVG). clarity(0~1)에 따라 흐림→선명.
function CuteFace({ size }: { size: number }) {
  return (
    <svg viewBox="0 0 100 100" width={size} height={size} aria-label="LBC 캐릭터">
      {/* 머리카락 */}
      <path d="M18 54 C18 28 36 16 50 16 C64 16 82 28 82 54 C82 45 71 35 50 35 C29 35 18 45 18 54 Z" fill="#a9785c" />
      <path d="M19 52 C16 62 17 70 21 77 C14 66 14 53 19 46 Z" fill="#a9785c" />
      <path d="M81 52 C84 62 83 70 79 77 C86 66 86 53 81 46 Z" fill="#a9785c" />
      {/* 얼굴 */}
      <circle cx="50" cy="56" r="29" fill="#ffe0cf" />
      {/* 리본(귀여움 포인트) */}
      <g fill="#ff8fab">
        <path d="M50 17 L39 11 L39 23 Z" />
        <path d="M50 17 L61 11 L61 23 Z" />
        <circle cx="50" cy="17" r="3.6" />
      </g>
      {/* 눈 */}
      <circle cx="40" cy="57" r="4.6" fill="#3b2b2b" />
      <circle cx="60" cy="57" r="4.6" fill="#3b2b2b" />
      <circle cx="41.7" cy="55.3" r="1.5" fill="#fff" />
      <circle cx="61.7" cy="55.3" r="1.5" fill="#fff" />
      {/* 볼터치 */}
      <circle cx="33" cy="65" r="4.2" fill="#ff9aa2" opacity="0.55" />
      <circle cx="67" cy="65" r="4.2" fill="#ff9aa2" opacity="0.55" />
      {/* 입 */}
      <path d="M44 68 Q50 74 56 68" stroke="#c0566b" strokeWidth="2.2" fill="none" strokeLinecap="round" />
    </svg>
  );
}

export function Character({
  clarity = 1,
  size = 84,
  animate = false,
}: {
  clarity?: number;
  size?: number;
  animate?: boolean;
}) {
  const blur = Math.max(0, (1 - clarity) * 8);
  return (
    <div className="char-wrap">
      <div
        className={`char${animate ? " char--animate" : ""}`}
        style={animate ? undefined : { filter: `blur(${blur}px)`, opacity: 0.55 + clarity * 0.45 }}
      >
        <CuteFace size={size} />
      </div>
    </div>
  );
}

// 진단 정확도 게이지
export function Gauge({ percent }: { percent: number }) {
  const p = Math.round(percent);
  return (
    <div>
      <div className="gauge">
        <div className="gauge__fill" style={{ width: `${p}%` }} />
      </div>
      <div className="muted" style={{ marginTop: 4 }}>진단 정확도 {p}%</div>
    </div>
  );
}
