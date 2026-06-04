import { gqlRequest } from "@/services/config";
import { exportToCSV } from "@/utils/export";

export type DiseaseLeafRow = {
  id: number;
  disease: string;
  gene: string;
  type: string;
  mod: string;
  mod_html: string;
  modification_enzyme: string;
  Mechanism: string;
  comments: string;
  pmid: string;
  source: string;
  _pmidList: Array<{ id: string; source: string }>;
};

export type DiseaseGroupRow = {
  label: string;
  children: DiseaseLeafRow[];
};

type DiseaseResp =
  | {
      __typename: "DiseaseList";
      total_count: number;
      has_more: boolean;
      items: Array<{
        id?: number;
        category?: string;
        disease?: string;
        gene?: string;
        rna_modification?: string;
        trna_species?: string;
        modification_enzyme?: string;
        mechanism?: string;
        pmid?: string;
        comments?: string;
        source?: string;
      }>;
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

type DiseaseItem = Extract<DiseaseResp, { __typename: "DiseaseList" }>["items"][number];
export type DiseaseRawRow = DiseaseLeafRow & { category: string };

const splitSemi = (val: unknown) =>
  String(val || "")
    .split(";")
    .map((s) => s.trim())
    .filter(Boolean);

const formatModHtml = (text: string) => {
  if (!text) return "";
  const f = ($1: string) => $1.replace(",", "").replaceAll("p", "b");
  const reg1 = /[0-9]+/g;
  const reg2 = /,<sup>[0-9]+<\/sup>/g;
  let res = String(text).replace(reg1, "<sup>$&</sup>");
  res = res.replace(reg2, f);
  return res.replaceAll("Y", "Ψ").replaceAll("tau", "τ");
};

const CATEGORY_LABELS: Record<string, string> = {
  "Mitochondrial Disease": "Mitochondrial disease",
  "Neurological Disorder": "Neurological disorder",
  Cancer: "Cancer",
  Diabete: "Diabetes",
  Diabetes: "Diabetes",
};

const CATEGORY_ORDER = ["Mitochondrial Disease", "Neurological Disorder", "Cancer", "Diabete", "Diabetes"];

export const ModToDiseaseService = {
  async fetchAllDiseases() {
    const query = `
      query GetDiseases($page: PaginationInput) {
        all_diseases(page: $page) {
          __typename
          ... on DiseaseList {
            total_count
            has_more
            items {
              id
              category
              disease
              gene
              rna_modification
              trna_species
              modification_enzyme
              mechanism
              pmid
              comments
              source
            }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const limit = 1000;
    let offset = 0;
    const out: DiseaseItem[] = [];

    while (true) {
      const res: any = await gqlRequest({ query, variables: { page: { limit, offset } } });
      const data = res?.data?.all_diseases as DiseaseResp | undefined;
      if (!data) throw new Error("Empty GraphQL response");
      if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

      const items = data.items || [];
      out.push(...items);
      offset += items.length;
      if (!data.has_more) break;
      if (items.length === 0) break;
    }

    return out.map((it: DiseaseItem, idx: number): DiseaseRawRow => {
      const pmids = splitSemi(it?.pmid);
      const sources = splitSemi(it?.source);
      const list = pmids.map((id, i) => ({ id, source: sources[i] || "r" }));
      return {
        id: Number(it?.id ?? idx + 1),
        category: String(it?.category ?? ""),
        disease: String(it?.disease ?? ""),
        gene: String(it?.gene ?? ""),
        mod: String(it?.rna_modification ?? ""),
        mod_html: formatModHtml(String(it?.rna_modification ?? "")),
        type: String(it?.trna_species ?? ""),
        modification_enzyme: String(it?.modification_enzyme ?? ""),
        Mechanism: String(it?.mechanism ?? ""),
        comments: String(it?.comments ?? ""),
        pmid: String(it?.pmid ?? ""),
        source: String(it?.source ?? ""),
        _pmidList: list,
      };
    });
  },

  buildTree(items: DiseaseRawRow[]): DiseaseGroupRow[] {
    const groups = new Map<string, DiseaseGroupRow>();

    const ensure = (cat: string) => {
      const key = cat || "Other";
      if (!groups.has(key)) groups.set(key, { label: CATEGORY_LABELS[key] || key, children: [] });
      return groups.get(key)!;
    };

    items.forEach((row) => {
      ensure(String(row.category || "")).children.push(row);
    });

    const ordered: DiseaseGroupRow[] = [];
    for (const k of CATEGORY_ORDER) {
      const g = groups.get(k);
      if (g) ordered.push(g);
    }
    for (const [k, g] of groups.entries()) {
      if (!CATEGORY_ORDER.includes(k)) ordered.push(g);
    }
    return ordered;
  },

  downloadCSV(rows: any[], fileName = "tmodbase_disease.csv") {
    exportToCSV(rows, fileName);
  },

  toPub(id: string) {
    const v = String(id || "").trim();
    if (!v) return;
    window.open(`https://pubmed.ncbi.nlm.nih.gov/${encodeURIComponent(v)}`, "_blank");
  },
};
