import "@testing-library/jest-dom";

// jsdom 미구현 브라우저 API 폴리필 (미리보기 사진 등)
if (!globalThis.URL.createObjectURL) {
  globalThis.URL.createObjectURL = () => "blob:mock";
}
