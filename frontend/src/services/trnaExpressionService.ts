import { gqlRequest } from "@/services/config";

export const ENZYME_DICT: Record<string, string[]> = {
  "tRNA-Ala-AGC-8": ["TRMT11", "DUS1L", "DUS2", "TRMT44", "ADAT2", "TRMT1", "PUS3", "METTL1", "PUS10"],
  "tRNA-Ala-AGC-11": ["TRMT11", "DUS1L", "DUS2", "TRMT44", "ADAT2", "TRMT1", "PUS3", "METTL1", "PUS10"],
  "tRNA-Glu-CTC-1": ["TRMT11", "PUS10", "PUS1", "PUS7", "NSUN2", "DUS2"],
  "tRNA-Phe-GAA-1": ["TRMT11", "DUS1L", "TRMT1", "PUS1", "FTSJ1", "LCMT2", "TRMT12", "TYW3"],
};

export const TCGA_ABBR: Record<string, string> = {
  ACC: "Adrenocortical carcinoma",
  BLCA: "Bladder Urothelial Carcinoma",
  BRCA: "Breast invasive carcinoma",
  CESC: "Cervical squamous cell carcinoma and endocervical adenocarcinoma",
  CHOL: "Cholangiocarcinoma",
  COAD: "Colon adenocarcinoma",
  DLBC: "Lymphoid Neoplasm Diffuse Large B-cell Lymphoma",
  ESCA: "Esophageal carcinoma",
  GBM: "Glioblastoma multiforme",
  HNSC: "Head and Neck squamous cell carcinoma",
  KICH: "Kidney Chromophobe",
  KIRC: "Kidney renal clear cell carcinoma",
  KIRP: "Kidney renal papillary cell carcinoma",
  LGG: "Brain Lower Grade Glioma",
  LIHC: "Liver hepatocellular carcinoma",
  LUAD: "Lung adenocarcinoma",
  LUSC: "Lung squamous cell carcinoma",
  MESO: "Mesothelioma",
  OV: "Ovarian serous cystadenocarcinoma",
  PAAD: "Pancreatic adenocarcinoma",
  PCPG: "Pheochromocytoma and Paraganglioma",
  PRAD: "Prostate adenocarcinoma",
  READ: "Rectum adenocarcinoma",
  SARC: "Sarcoma",
  SKCM: "Skin Cutaneous Melanoma",
  STAD: "Stomach adenocarcinoma",
  TGCT: "Testicular Germ Cell Tumors",
  THCA: "Thyroid carcinoma",
  THYM: "Thymoma",
  UCEC: "Uterine Corpus Endometrial Carcinoma",
  UCS: "Uterine Carcinosarcoma",
  UVM: "Uveal Melanoma",
  COADREAD: "Colon adenocarcinoma/Rectum adenocarcinoma Esophageal carcinoma",
  FPPP: "FFPE Pilot Phase II",
  GBMLGG: "Glioma",
  KIPAN: "Pan-kidney cohort (KICH+KIRC+KIRP)",
  LAML: "Acute Myeloid Leukemia",
  STES: "Stomach and Esophageal carcinoma",
};

export const TCGA_PROJECTS = [
  "ACC",
  "BLCA",
  "BRCA",
  "CESC",
  "CHOL",
  "COAD",
  "DLBC",
  "ESCA",
  "GBM",
  "HNSC",
  "KICH",
  "KIRC",
  "KIRP",
  "LGG",
  "LIHC",
  "LUAD",
  "LUSC",
  "MESO",
  "OV",
  "PAAD",
  "PCPG",
  "PRAD",
  "READ",
  "SARC",
  "SKCM",
  "STAD",
  "TGCT",
  "THCA",
  "THYM",
  "UCEC",
  "UCS",
  "UVM",
] as const;
export type TrnaExpressionSeries = { name: "normal" | "tumor"; type: "bar"; data: number[]; color: string };

type TrnaExpressionResp =
  | { __typename: "TrnaExpressionList"; total_count: number; items: Array<{ project?: string; tumor?: string; normal?: string }>; trace_id?: string }
  | { __typename: "ErrorMessage"; message: string; code?: string };

type RmpResp =
  | { __typename: "RMPList"; total_count: number; items: Array<{ project?: string; tumor?: string; normal?: string }>; trace_id?: string }
  | { __typename: "ErrorMessage"; message: string; code?: string };

const stripProject = (project: string) => {
  const raw = String(project || "");
  const idx = raw.lastIndexOf("~");
  return idx >= 0 ? raw.slice(idx + 1) : raw;
};

const parseNumericArray = (raw: unknown) => {
  if (raw === null || raw === undefined) return [] as number[];
  if (Array.isArray(raw)) return raw.map((x) => Number(x)).filter((x) => Number.isFinite(x));
  const s = String(raw).trim();
  if (!s) return [];
  try {
    const normalized = s.replace(/'/g, '"');
    const arr = JSON.parse(normalized);
    if (!Array.isArray(arr)) return [];
    return arr.map((x) => Number(x)).filter((x) => Number.isFinite(x));
  } catch {
    return [];
  }
};

const avg = (raw: unknown) => {
  const arr = parseNumericArray(raw);
  if (arr.length === 0) return 0;
  return arr.reduce((a, b) => a + b, 0) / arr.length;
};

export const TrnaExpressionService = {
  getPresetTrnaList() {
    return Object.keys(ENZYME_DICT);
  },

  async fetchTrnaExpression(trnaName: string) {
    const query = `
      query GetTrnaExpr($name: String!, $page: PaginationInput) {
        trna_expression(name: $name, page: $page) {
          __typename
          ... on TrnaExpressionList { total_count items { project tumor normal } trace_id }
          ... on ErrorMessage { message code }
        }
      }
    `;
    const res: any = await gqlRequest({ query, variables: { name: trnaName, page: { limit: 200, offset: 0 } } });
    const data = res?.data?.trna_expression as TrnaExpressionResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");
    return { items: data.items || [], traceId: data.trace_id || "" };
  },

  async fetchRmpData(symbol: string) {
    const query = `
      query GetRmp($name: String!) {
        rmp_data(name: $name) {
          __typename
          ... on RMPList { total_count items { project tumor normal } trace_id }
          ... on ErrorMessage { message }
        }
      }
    `;
    const res: any = await gqlRequest({ query, variables: { name: symbol } });
    const data = res?.data?.rmp_data as RmpResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");
    return { items: data.items || [], traceId: data.trace_id || "" };
  },

  async getProcessedTrnaData(selectedTrna: string, normalization: boolean, relatedEnzymes: string[]) {
    const denomNormal: Record<string, number> = {};
    const denomTumor: Record<string, number> = {};
    for (const pj of TCGA_PROJECTS) {
      denomNormal[pj] = normalization ? 0.001 : 1;
      denomTumor[pj] = normalization ? 0.001 : 1;
    }

    if (normalization && relatedEnzymes.length > 0) {
      const res = await Promise.all(relatedEnzymes.map((e) => TrnaExpressionService.fetchRmpData(e)));
      for (const r of res) {
        for (const it of r.items) {
          const pj = stripProject(String(it?.project ?? ""));
          if (!(pj in denomNormal)) continue;
          denomNormal[pj] += avg(it?.normal);
          denomTumor[pj] += avg(it?.tumor);
        }
      }
    }

    const { items } = await TrnaExpressionService.fetchTrnaExpression(`${selectedTrna}-1`);
    const trnaNormal: Record<string, number> = {};
    const trnaTumor: Record<string, number> = {};
    for (const it of items) {
      const pj = stripProject(String(it?.project ?? ""));
      trnaNormal[pj] = avg(it?.normal);
      trnaTumor[pj] = avg(it?.tumor);
    }

    const normalData = TCGA_PROJECTS.map((pj) => ((trnaNormal[pj] ?? 0) / (denomNormal[pj] || 1)) * 1_000_000);
    const tumorData = TCGA_PROJECTS.map((pj) => ((trnaTumor[pj] ?? 0) / (denomTumor[pj] || 1)) * 1_000_000);

    const series: TrnaExpressionSeries[] = [
      { name: "normal", color: "#5470C6", data: normalData, type: "bar" },
      { name: "tumor", color: "#EE6666", data: tumorData, type: "bar" },
    ];

    return series;
  },
};
