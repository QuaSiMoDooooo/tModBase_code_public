import { gqlRequest } from "@/services/config";
import { TCGA_PROJECTS } from "@/services/trnaExpressionService";

export type RmpItem = {
  index: number;
  project: string;
  symbol: string;
  tumor: string;
  tumor_sample: string;
  normal: string;
  normal_sample: string;
};

type RmpResp =
  | { __typename: "RMPList"; total_count: number; items: RmpItem[]; trace_id?: string }
  | { __typename: "ErrorMessage"; message: string; code?: string };

const safeParseArray = (val: unknown): any[] => {
  if (Array.isArray(val)) return val;
  const raw = String(val ?? "").trim();
  if (!raw) return [];
  try {
    return JSON.parse(raw);
  } catch {
    try {
      return JSON.parse(raw.replace(/'/g, '"'));
    } catch {
      return [];
    }
  }
};

const avg = (arr: unknown[]) => {
  const nums = arr.map((x) => Number(x)).filter((n) => Number.isFinite(n));
  if (nums.length === 0) return 0;
  return nums.reduce((a, b) => a + b, 0) / nums.length;
};

export const EnzExpressionService = {
  tcgaProjects: TCGA_PROJECTS,

  async fetchRmpData(symbol: string): Promise<RmpItem[]> {
    const query = `
      query GetRMP($name: String!) {
        rmp_data(name: $name) {
          __typename
          ... on RMPList {
            total_count
            items { index project symbol tumor tumor_sample normal normal_sample }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;
    const res: any = await gqlRequest({ query, variables: { name: symbol } });
    const data = res?.data?.rmp_data as RmpResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");
    return (data.items || []).map((it) => ({
      index: Number((it as any)?.index ?? 0),
      project: String((it as any)?.project ?? ""),
      symbol: String((it as any)?.symbol ?? ""),
      tumor: String((it as any)?.tumor ?? ""),
      tumor_sample: String((it as any)?.tumor_sample ?? ""),
      normal: String((it as any)?.normal ?? ""),
      normal_sample: String((it as any)?.normal_sample ?? ""),
    }));
  },

  getCancerSeries(raw: RmpItem[]) {
    const byAbbr = new Map<string, RmpItem>();
    for (const it of raw) {
      const abbr = String(it.project || "").split("~")[1] || String(it.project || "");
      if (abbr) byAbbr.set(abbr, it);
    }

    const normalData = EnzExpressionService.tcgaProjects.map((abbr) => {
      const it = byAbbr.get(abbr);
      return it ? avg(safeParseArray(it.normal)) : 0;
    });
    const tumorData = EnzExpressionService.tcgaProjects.map((abbr) => {
      const it = byAbbr.get(abbr);
      return it ? avg(safeParseArray(it.tumor)) : 0;
    });

    return [
      { name: "normal", color: "#6688CC", data: normalData, type: "bar" as const },
      { name: "tumor", color: "#FF6A3D", data: tumorData, type: "bar" as const },
    ];
  },

  getSampleSource(raw: RmpItem[], cancerAbbr: string) {
    const target = raw.find((it) => String(it.project || "").split("~")[1] === cancerAbbr);
    if (!target) return [];
    const normals = safeParseArray(target.normal);
    const normalNames = safeParseArray(target.normal_sample);
    const tumors = safeParseArray(target.tumor);
    const tumorNames = safeParseArray(target.tumor_sample);

    const formatted: Array<{ name: string; expression: number; sample: "normal" | "tumor" }> = [];
    normals.forEach((val, i) => {
      formatted.push({ name: String(normalNames[i] ?? `normal_${i + 1}`), expression: Number(val) || 0, sample: "normal" });
    });
    tumors.forEach((val, i) => {
      formatted.push({ name: String(tumorNames[i] ?? `tumor_${i + 1}`), expression: Number(val) || 0, sample: "tumor" });
    });
    return formatted;
  },
};
