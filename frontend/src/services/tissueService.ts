import { gqlRequest } from "@/services/config";

export type TissuePoint = {
  dataset_info: string;
  pos_index: number;
  value: number;
};

type TissueResponse =
  | { __typename: "TissueResultList"; total_count: number; items: TissuePoint[]; trace_id?: string }
  | { __typename: "ErrorMessage"; message: string; code?: string };

export const TissueService = {
  getDatasetPath(label: number) {
    const maps: Record<number, string> = {
      1: "DM_MMU_T~cell_set1_Naive;DM_MMU_T~cell_set1_20;DM_MMU_T~cell_set1_48_hi~CD62L;DM_MMU_T~cell_set1_48_lo~CD62L;DM_MMU_T~cell_set1_72_hi~CD62L;DM_MMU_T~cell_set1_72_lo~CD62L;DM_MMU_T~cell_set2_20;DM_MMU_T~cell_set2_48;DM_MMU_T~cell_set2_72;DM_MMU_T~cell_set2_Navie",
      2: "DM_MMU_MC57G_mock;DM_MMU_MC57G_MHV68",
      3: "AQ_MTU_S4;AQ_MTU_S0;AQ_MTU_S10",
    };
    return maps[label] || maps[1];
  },

  async fetchTissueData(label: number, trnaName: string, base: string) {
    const datasets = this.getDatasetPath(label);
    const formattedTRNA = String(trnaName || "").replaceAll("-", "_");

    const query = `
      query GetTissue($ds: String!, $n: String!, $b: String!) {
        tissue_analysis(datasets: $ds, name: $n, base: $b) {
          __typename
          ... on TissueResultList {
            total_count
            items { dataset_info pos_index value }
          }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const res: any = await gqlRequest({
      query,
      variables: { ds: datasets, n: formattedTRNA, b: base },
    });

    const result = res?.data?.tissue_analysis as TissueResponse | undefined;
    if (!result) throw new Error("Empty GraphQL response");
    if (result.__typename === "ErrorMessage") throw new Error(result.message || "Query error");

    const raw = Array.isArray(result.items) ? result.items : [];

    const xAxisData: string[] = [];
    const seen = new Set<string>();
    for (const p of raw) {
      const key = String(p.dataset_info || "");
      if (!seen.has(key)) {
        seen.add(key);
        xAxisData.push(key);
      }
    }

    const seriesData = raw.map((p) => [p.dataset_info, (p.pos_index ?? 0) + 1, p.value ?? 0]);

    return { seriesData, xAxisData };
  },
};

