import { gqlRequest } from "@/services/config";

export type RmpDERow = {
  id: number;
  project: string;
  name: string;
  logFC: number;
  p_value: number;
  adj_p_value: number;
};

export type VolcanoPoint = { name: string; value: [number, number] };

type RmpDeResp =
  | { __typename: "RmpDEList"; total_count: number; items: any[]; trace_id?: string }
  | { __typename: "ErrorMessage"; message: string; code?: string };

const num = (v: unknown) => {
  const n = Number(v);
  return Number.isFinite(n) ? n : 0;
};

export const EnzymeDeService = {
  async getRmpDe(project: string) {
    const query = `
      query GetRmpDE($pj: String!, $page: PaginationInput) {
        rmp_de_query(project: $pj, page: $page) {
          __typename
          ... on RmpDEList { total_count items { id name logFC pvalue adj_pvalue project } trace_id }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const pageSize = 2000;
    const rows: RmpDERow[] = [];
    let offset = 0;
    let totalCount = 0;
    let traceId = "";

    while (true) {
      const res: any = await gqlRequest({ query, variables: { pj: project, page: { limit: pageSize, offset } } });
      const data = res?.data?.rmp_de_query as RmpDeResp | undefined;
      if (!data) throw new Error("Empty GraphQL response");
      if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

      totalCount = num(data.total_count);
      traceId = String((data as any).trace_id || traceId);
      const items = data.items || [];
      for (const it of items) {
        const p = num(it?.pvalue);
        rows.push({
          id: Number(it?.id ?? 0),
          project: String(it?.project ?? project),
          name: String(it?.name ?? "").replaceAll("~", "-"),
          logFC: num(it?.logFC),
          p_value: p,
          adj_p_value: num(it?.adj_pvalue ?? it?.adj_p_value),
        });
      }

      offset += items.length;
      if (items.length === 0) break;
      if (totalCount > 0 && offset >= totalCount) break;
      if (items.length < pageSize) break;
    }

    const chartData: VolcanoPoint[] = rows
      .filter((r) => Number.isFinite(r.logFC))
      .map((r) => ({
        name: r.name,
        value: [num(r.logFC), r.p_value > 0 ? -Math.log10(r.p_value) : 0],
      }));

    return { rows, chartData, traceId };
  },
};

