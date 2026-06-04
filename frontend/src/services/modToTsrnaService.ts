import { gqlRequest } from "@/services/config";
import { exportToCSV } from "@/utils/export";

export type TsRow = {
  id: number;
  name: string;
  mod: string;
  modification_html: string;
  position: string;
  tRF: string;
  type: string;
  tsRNAid: string;
  start: string;
  end: string;
  seq: string;
};

export type TsModificationRow = {
  id: number;
  tRNA: string;
  enz: string;
  site: string;
  type: string;
  species: string;
  mechanism: string;
  ref: string;
};

type TSResp =
  | {
      __typename: "TSList";
      total_count: number;
      has_more: boolean;
      items: Array<{
        id?: number;
        tRF?: string;
        tRNA?: string;
        type?: string;
        seq?: string;
        tsRNAid?: string;
        name?: string;
        mod?: string;
        position?: string;
        start?: string;
        end?: string;
      }>;
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

type TsModResp =
  | {
      __typename: "TsModificationList";
      total_count: number;
      has_more: boolean;
      items: Array<{
        id?: number;
        tRNA?: string;
        modification_enzyme?: string;
        modification_site?: string;
        modification_type?: string;
        species?: string;
        mechanism?: string;
        references?: string;
      }>;
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

const formatModHtml = (text: string) => {
  if (!text) return "";
  return String(text).replaceAll("Y", "Ψ").replace(/[0-9]+/g, "<sup>$&</sup>");
};

export const ModToTsrnaService = {
  formatModHtml,

  toTS(id: string) {
    const v = String(id || "").trim();
    if (!v) return;
    window.open(`https://rna.sysu.edu.cn/tsRFun/searchDetail-tsRNA.php?tsRNAid=${encodeURIComponent(v)}`, "_blank");
  },

  toPub(id: string) {
    const v = String(id || "").trim();
    if (!v) return;
    window.open(`https://pubmed.ncbi.nlm.nih.gov/${encodeURIComponent(v)}`, "_blank");
  },

  async fetchAllTs(): Promise<TsRow[]> {
    const query = `
      query GetAllTs($page: PaginationInput) {
        all_ts(page: $page) {
          __typename
          ... on TSList {
            total_count
            has_more
            items { id tRF tRNA type seq tsRNAid name mod position start end }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const limit = 1000;
    let offset = 0;
    const out: TsRow[] = [];

    while (true) {
      const res: any = await gqlRequest({ query, variables: { page: { limit, offset } } });
      const data = res?.data?.all_ts as TSResp | undefined;
      if (!data) throw new Error("Empty GraphQL response");
      if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

      const items = data.items || [];
      for (const it of items) {
        const mod = String(it?.mod ?? "");
        out.push({
          id: Number(it?.id ?? 0),
          name: String(it?.name ?? ""),
          mod,
          modification_html: formatModHtml(mod),
          position: String(it?.position ?? ""),
          tRF: String(it?.tRF ?? ""),
          type: String(it?.type ?? ""),
          tsRNAid: String(it?.tsRNAid ?? ""),
          start: String(it?.start ?? ""),
          end: String(it?.end ?? ""),
          seq: String(it?.seq ?? ""),
        });
      }

      offset += items.length;
      if (!data.has_more) break;
      if (items.length === 0) break;
    }

    return out;
  },

  async fetchTsModifications(): Promise<TsModificationRow[]> {
    const query = `
      query GetTsMods($page: PaginationInput) {
        ts_modifications(page: $page) {
          __typename
          ... on TsModificationList {
            total_count
            has_more
            items { id tRNA modification_enzyme modification_site modification_type species mechanism references }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const limit = 1000;
    let offset = 0;
    const out: TsModificationRow[] = [];

    while (true) {
      const res: any = await gqlRequest({ query, variables: { page: { limit, offset } } });
      const data = res?.data?.ts_modifications as TsModResp | undefined;
      if (!data) throw new Error("Empty GraphQL response");
      if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

      const items = data.items || [];
      for (const it of items) {
        out.push({
          id: Number(it?.id ?? 0),
          tRNA: String(it?.tRNA ?? ""),
          enz: String(it?.modification_enzyme ?? ""),
          site: String(it?.modification_site ?? ""),
          type: String(it?.modification_type ?? ""),
          species: String(it?.species ?? ""),
          mechanism: String(it?.mechanism ?? ""),
          ref: String(it?.references ?? ""),
        });
      }

      offset += items.length;
      if (!data.has_more) break;
      if (items.length === 0) break;
    }

    return out;
  },

  downloadCSV(data: any[], fileName = "data.csv") {
    exportToCSV(data, fileName);
  },
};

