import { useRef, useState } from "react";
import { PhoneFrame } from "../ui";

export function S002Capture({ onNext }: { onNext: (file: File) => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string>("");
  const [camOn, setCamOn] = useState(false);
  const [camError, setCamError] = useState("");
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);

  function setFromBlob(blob: Blob) {
    const f = new File([blob], "capture.jpg", { type: "image/jpeg" });
    setFile(f);
    setPreview(URL.createObjectURL(f));
  }

  function pick(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0] ?? null;
    setFile(f);
    setPreview(f ? URL.createObjectURL(f) : "");
  }

  // 카메라 켜기 (웹캠)
  async function startCamera() {
    setCamError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user" },
        audio: false,
      });
      streamRef.current = stream;
      setCamOn(true);
      // video 요소에 스트림 연결 (다음 렌더 후)
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          videoRef.current.play().catch(() => {});
        }
      }, 50);
    } catch {
      setCamError("카메라를 열 수 없습니다. 권한을 허용했는지 확인하거나 '사진 선택'을 이용하세요.");
    }
  }

  function stopCamera() {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    setCamOn(false);
  }

  // 현재 영상 프레임을 사진으로 캡처
  function shoot() {
    const v = videoRef.current;
    if (!v) return;
    const w = v.videoWidth || 300;
    const h = v.videoHeight || 300;
    const c = document.createElement("canvas");
    c.width = w;
    c.height = h;
    c.getContext("2d")!.drawImage(v, 0, 0, w, h);
    c.toBlob((b) => b && setFromBlob(b), "image/jpeg", 0.92);
    stopCamera();
  }

  // 데모용 샘플(고정 패턴)
  function useSample() {
    const c = document.createElement("canvas");
    c.width = 300;
    c.height = 300;
    const ctx = c.getContext("2d")!;
    const img = ctx.createImageData(300, 300);
    for (let p = 0; p < 300 * 300; p++) {
      const i = p * 4;
      const val = 90 + ((p * 37) % 90);
      img.data[i] = val;
      img.data[i + 1] = val;
      img.data[i + 2] = val;
      img.data[i + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    c.toBlob((b) => b && onNext(new File([b], "sample.jpg", { type: "image/jpeg" })), "image/jpeg", 0.9);
  }

  return (
    <PhoneFrame title="진단 촬영">
      <h2 className="screen-title">얼굴을 가이드에 맞춰 촬영</h2>

      <div className="card card--soft center">
        {camOn ? (
          <video ref={videoRef} playsInline muted style={{ width: "100%", borderRadius: 10, background: "#000" }} />
        ) : preview ? (
          <img src={preview} alt="미리보기" style={{ width: "100%", borderRadius: 10 }} />
        ) : (
          <div style={{ padding: "40px 0", color: "#9aa5b5" }}>
            <div style={{ fontSize: 48 }}>📷</div>
            얼굴 윤곽 가이드
          </div>
        )}
      </div>

      {camError && <p className="muted" style={{ color: "#d33" }}>{camError}</p>}

      {camOn ? (
        <>
          <button className="btn" onClick={shoot}>📸 지금 촬영</button>
          <button className="btn btn--ghost" onClick={stopCamera}>취소</button>
        </>
      ) : (
        <>
          <button className="btn btn--ghost" onClick={startCamera}>📷 카메라로 촬영</button>
          <label className="btn btn--ghost" style={{ textAlign: "center" }}>
            🖼️ 사진 선택 (앨범)
            <input type="file" accept="image/*" onChange={pick} style={{ display: "none" }} />
          </label>
          <button className="btn" disabled={!file} onClick={() => file && onNext(file)}>
            다음 (설문으로)
          </button>
          <button className="btn btn--ghost" onClick={useSample}>
            📷 샘플 사진으로 진행 (데모용)
          </button>
        </>
      )}

      <p className="muted center">* 사진이 너무 어둡거나 흐릴 때만 재촬영을 안내합니다.</p>
    </PhoneFrame>
  );
}
