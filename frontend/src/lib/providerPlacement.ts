import type { ProviderSettings } from "../api/types";

/** Chỗ của thẻ nhà cung cấp trong Cài đặt: nhóm đang dùng hay chưa, và đã có key chưa (được xếp trước). */
export interface Placement {
  active: boolean;
  hasKey: boolean;
}

// Chỉ những model có thể chọn trong notebook mới thuộc nhóm đang dùng.
export function placementOf(p: ProviderSettings): Placement {
  return {
    active: p.has_key && p.available && p.enabled !== false && !!(p.selected_models?.length || p.selected_model),
    hasKey: p.has_key,
  };
}

/**
 * Chia nhà cung cấp thành nhóm đang dùng và chưa dùng. `held` là chỗ của các thẻ đang mở: lưu hay xoá key không
 * chuyển thẻ đi ngay, vì sang nhóm khác thì React tạo thẻ mới đang đóng và lời báo của máy chủ mất theo thẻ cũ.
 */
export function placeProviders(items: ProviderSettings[], held: Record<string, Placement> = {}) {
  const placed = items.map((p) => ({ p, at: held[p.id] ?? placementOf(p) }));
  return {
    active: placed.filter(({ at }) => at.active).map(({ p }) => p),
    idle: placed
      .filter(({ at }) => !at.active)
      .sort((a, b) => Number(b.at.hasKey) - Number(a.at.hasKey))
      .map(({ p }) => p),
  };
}
