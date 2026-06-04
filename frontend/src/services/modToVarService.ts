import { gqlRequest } from "@/services/config";
import { exportToCSV } from "@/utils/export";

export type ModToVarRow = {
  id: number;
  parent: string;
  child: string;
  chromosome: string;
  position: string;
  modification: string;
  modification_html: string;
  snp: string;
  alleles: string;
  type: string;
  chrpos: string;
};

type SnpsResp =
  | {
      __typename: "SNPList";
      total_count: number;
      has_more: boolean;
      items: Array<{
        f1?: string;
        V1?: string;
        parent?: string;
        child?: string;
        modification?: string;
        chr?: string;
        position?: string;
        rs?: string;
        type?: string;
        Allele?: string;
        chrpos?: string;
      }>;
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

type SnpsItem = Extract<SnpsResp, { __typename: "SNPList" }>["items"][number];

const formatModHtml = (text: string) => {
  if (!text) return "";
  const f = ($1: string) => $1.replace(",", "").replaceAll("p", "b");
  const reg1 = /[0-9]+/g;
  const reg2 = /,<sup>[0-9]+<\/sup>/g;
  let res = String(text).replace(reg1, "<sup>$&</sup>");
  res = res.replace(reg2, f);
  return res.replaceAll("Y", "Ψ").replaceAll("tau", "τ");
};

const stripChr = (v: unknown) => String(v || "").replace(/^chr/i, "");

export const ModToVarService = {
  async fetchAllSnps() {
    const query = `
      query GetAllSnps($page: PaginationInput) {
        all_snps(page: $page) {
          __typename
          ... on SNPList {
            total_count
            has_more
            items {
              parent
              child
              modification
              chr
              position
              rs
              type
              Allele
              chrpos
              f1
              V1
            }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const limit = 2000;
    let offset = 0;
    const out: SnpsItem[] = [];

    while (true) {
      const res: any = await gqlRequest({ query, variables: { page: { limit, offset } } });
      const data = res?.data?.all_snps as SnpsResp | undefined;
      if (!data) throw new Error("Empty GraphQL response");
      if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

      const items = data.items || [];
      out.push(...items);
      offset += items.length;
      if (!data.has_more) break;
      if (items.length === 0) break;
    }

    return out.map((it: SnpsItem, idx: number): ModToVarRow => {
      const parent = String(it?.parent ?? it?.f1 ?? "");
      const child = String(it?.child ?? it?.V1 ?? "");
      const modification = String(it?.modification ?? "");
      return {
        id: idx + 1,
        parent,
        child,
        chromosome: stripChr(it?.chr),
        position: String(it?.position ?? ""),
        modification,
        modification_html: formatModHtml(modification),
        snp: String(it?.rs ?? ""),
        alleles: String(it?.Allele ?? ""),
        type: String(it?.type ?? "").trim().toLowerCase(),
        chrpos: String(it?.chrpos ?? ""),
      };
    });
  },

  downloadCSV(rows: any[], fileName = "tmodbase_variation.csv") {
    exportToCSV(rows, fileName);
  },

  toSNP(rs: string) {
    const v = String(rs || "").trim();
    if (!v) return;
    window.open(`https://www.ncbi.nlm.nih.gov/snp/${encodeURIComponent(v)}`, "_blank");
  },
};
