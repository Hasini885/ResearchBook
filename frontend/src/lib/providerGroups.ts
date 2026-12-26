import type { ProviderSettings } from "../api/types";
import { t } from "../i18n";
import { type Placement, placeProviders } from "./providerPlacement";

// Phân theo API mà ResearchBook gọi. Perplexity dùng Orchestrator, MAI dùng riêng /mai/v1.
const multiVendor = new Set(["openrouter", "groq", "commandcode", "perplexity", "cerebras", "nvidia", "together"]);

export function providerGroups<T>(items: T[], identify: (item: T) => string, isCustom: (item: T) => boolean) {
  const direct: T[] = [];
  const platforms: T[] = [];
  const custom: T[] = [];
  for (const item of items) {
    if (isCustom(item)) custom.push(item);
    else if (multiVendor.has(identify(item))) platforms.push(item);
    else direct.push(item);
  }
  return [
    { id: "direct", title: t("Hãng phát triển AI"), items: direct },
    { id: "platforms", title: t("Nền tảng đa hãng"), items: platforms },
    { id: "custom", title: t("Nhà cung cấp tuỳ chỉnh"), items: custom },
  ].filter((group) => group.items.length);
}

/** Nhóm đang dùng ở trên, chưa dùng ở dưới; thẻ có trong `held` (đang mở) đứng yên chỗ cũ. */
export function settingsProviderGroups(providers: ProviderSettings[], held?: Record<string, Placement>) {
  const groups = providerGroups(providers, (p) => p.id, (p) => !!p.custom_kind).map((g) => ({
    ...g,
    ...placeProviders(g.items, held),
  }));
  return [
    ...groups.map(({ id, title, active }) => ({ id, title, active: true, items: active })),
    ...groups.map(({ id, title, idle }) => ({ id, title, active: false, items: idle })),
  ].filter((group) => group.items.length);
}
