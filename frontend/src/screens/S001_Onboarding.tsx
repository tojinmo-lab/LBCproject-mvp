import { useState } from "react";
import { Character, PhoneFrame } from "../ui";

export function S001Onboarding({ onStart }: { onStart: () => void }) {
  const [agree, setAgree] = useState(false);
  return (
    <PhoneFrame title="시작하기">
      <h2 className="screen-title">AI 피부·노화 진단</h2>
      <div className="card card--soft center">
        <Character clarity={1} size={92} />
        <p>피부 상태를 진단하고<br />나에게 맞는 솔루션을 찾아드립니다.</p>
      </div>
      <label className="check">
        <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} />
        <span>(필수) 얼굴·건강정보 수집에 동의합니다.
          <br /><span className="muted">민감정보는 진단 목적에만 사용됩니다.</span>
        </span>
      </label>
      <button className="btn" disabled={!agree} onClick={onStart}>
        진단 시작하기
      </button>
      {!agree && <p className="muted center">필수 항목에 동의해주세요.</p>}
    </PhoneFrame>
  );
}
