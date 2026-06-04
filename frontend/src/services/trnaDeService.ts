import { gqlRequest } from "@/services/config";

export const PROJECT_LIST = [
  { abbr: "CESC", name: "Cervical squamous cell carcinoma and endocervical adenocarcinoma" },
  { abbr: "CHOL", name: "Cholangiocarcinoma" },
  { abbr: "COAD", name: "Colon adenocarcinoma" },
  { abbr: "ESCA", name: "Esophageal carcinoma" },
  { abbr: "HNSC", name: "Head and Neck squamous cell carcinoma" },
  { abbr: "KICH", name: "Kidney Chromophobe" },
  { abbr: "KIRC", name: "Kidney renal clear cell carcinoma" },
  { abbr: "KIRP", name: "Kidney renal papillary cell carcinoma" },
  { abbr: "LICH", name: "Liver hepatocellular carcinoma" },
  { abbr: "LUAD", name: "Lung adenocarcinoma" },
  { abbr: "PCPG", name: "Pheochromocytoma and Paraganglioma" },
  { abbr: "PRAD", name: "Prostate adenocarcinoma" },
  { abbr: "SKCM", name: "Skin Cutaneous Melanoma" },
  { abbr: "STAD", name: "Stomach adenocarcinoma" },
  { abbr: "THCA", name: "Thyroid carcinoma" },
  { abbr: "THYM", name: "Thymoma" },
  { abbr: "UCEC", name: "Uterine Corpus Endometrial Carcinoma" },
] as const;

export type TrnaDERow = {
  id: number;
  project: string;
  name: string;
  logFC: number;
  p_value: number;
  adj_p_value: number;
};

export type VolcanoPoint = { name: string; value: [number, number] };

type TrnaDeResp =
  | { __typename: "TrnaDEList"; total_count: number; items: any[]; trace_id?: string }
  | { __typename: "ErrorMessage"; message: string; code?: string };

const num = (v: unknown) => {
  const n = Number(v);
  return Number.isFinite(n) ? n : 0;
};

export const TrnaDeService = {
  async getTrnaDe(project: string) {
    const query = `
      query GetDE($pj: String!, $page: PaginationInput) {
        trna_de_query(project: $pj, page: $page) {
          __typename
          ... on TrnaDEList { total_count items { id name logFC pvalue adj_pvalue project } trace_id }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const res: any = await gqlRequest({ query, variables: { pj: project, page: { limit: 3000, offset: 0 } } });
    const data = res?.data?.trna_de_query as TrnaDeResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

    const rows: TrnaDERow[] = (data.items || []).map((it: any) => {
      const p = num(it?.pvalue);
      return {
        id: Number(it?.id ?? 0),
        project: String(it?.project ?? project),
        name: String(it?.name ?? "").replaceAll("~", "-"),
        logFC: num(it?.logFC),
        p_value: p,
        adj_p_value: num(it?.adj_pvalue ?? it?.adj_p_value),
      };
    });

    const chartData: VolcanoPoint[] = rows.map((r) => ({
      name: r.name,
      value: [num(r.logFC), r.p_value > 0 ? -Math.log10(r.p_value) : 0],
    }));

    return { rows, chartData, traceId: data.trace_id || "" };
  },
};

