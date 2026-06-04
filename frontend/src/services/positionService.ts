import { gqlRequest } from "@/services/config";

export type PositionSpecies = "Homo sapiens" | "Mus musculus" | "Saccharomyces cerevisiae";

export type PositionDatasetEvidence = {
  id: string;
  values: number[];
  isSignificant: boolean;
};

export type PositionRow = {
  name: string;
  rawText: string;
  datasets: PositionDatasetEvidence[];
  nums: number;
  max: number;
};

type PositionResp =
  | {
      __typename: "PositionList";
      total_count: number;
      has_more?: boolean;
      items: Array<{ id?: string; position_id?: string; text?: string }>;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

const parseDatasets = (text: string) => {
  const parts = String(text || "")
    .replace(/\],/g, "];")
    .split(";")
    .map((s) => s.trim())
    .filter((s) => Boolean(s) && s.includes(":"));

  const datasets: PositionDatasetEvidence[] = [];
  let significantCount = 0;

  for (const seg of parts) {
    const [idRaw, valRaw] = seg.split(":");
    const id = String(idRaw || "").trim();
    if (!id) continue;

    try {
      const values = JSON.parse(String(valRaw || "[]")) as unknown;
      const arr = Array.isArray(values) ? values.map((x) => Number(x)) : [];
      const nums = arr.filter((x) => Number.isFinite(x)) as number[];
      const baseValues = [nums[0] ?? 0, nums[1] ?? 0, nums[2] ?? 0, nums[3] ?? 0];
      const baseSum = baseValues.reduce((acc, curr) => acc + curr, 0);
      const isSignificant = baseSum > 0.15;
      if (isSignificant) significantCount += 1;
      datasets.push({ id, values: baseValues, isSignificant });
    } catch {
      continue;
    }
  }

  return { datasets, significantCount, max: parts.length };
};

export const PositionService = {
  async fetchPositionList(species: PositionSpecies): Promise<PositionRow[]> {
    const query = `
      query GetPos($species: String!, $page: PaginationInput) {
        species_position(species: $species, page: $page) {
          __typename
          ... on PositionList {
            total_count
            has_more
            items { id position_id text }
          }
          ... on ErrorMessage { message code }
        }
      }
    `;
    const pageSize = 1000;
    const allRows: PositionRow[] = [];
    let offset = 0;
    let totalCount = 0;

    while (true) {
      const res: any = await gqlRequest({ query, variables: { species, page: { limit: pageSize, offset } } });
      const data = res?.data?.species_position as PositionResp | undefined;
      if (!data) throw new Error("Empty GraphQL response");
      if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

      totalCount = Number(data.total_count || 0);
      const items = data.items || [];
      for (const it of items) {
        const rawText = String(it?.text ?? "");
        const { datasets, significantCount, max } = parseDatasets(rawText);
        allRows.push({
          name: String(it?.position_id ?? it?.id ?? ""),
          rawText,
          datasets,
          nums: significantCount,
          max,
        });
      }

      offset += items.length;
      const hasMore = Boolean(data.has_more);
      if (!hasMore) break;
      if (items.length === 0) break;
      if (totalCount > 0 && offset >= totalCount) break;
    }

    return allRows.sort((a, b) => b.nums - a.nums);
  },

  formatExportData(rows: PositionRow[]) {
    return rows.map(({ name, rawText, nums, max }) => ({ name, text: rawText, nums, max }));
  },
};
