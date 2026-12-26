import type { IndexStatus } from "../../api/types";

export type IndexState = Exclude<IndexStatus["phase"], "indexing"> | "reading" | "fallback" | "waiting";

/**
 * Trạng thái của dòng "đọc hiểu" cuối cột Nguồn. Lúc phase = "indexing" có ba trường hợp: đang đọc, đang đọc bằng
 * bộ khác vì bộ đã chọn chưa dùng được, và gặp lỗi (key bị từ chối, mất mạng...) nên đang chờ để thử lại.
 */
export function indexState(st: Pick<IndexStatus, "phase" | "notice">): IndexState {
  if (st.phase !== "indexing") return st.phase;
  if (st.notice === "retry") return "waiting";
  return st.notice === "fallback" ? "fallback" : "reading";
}
