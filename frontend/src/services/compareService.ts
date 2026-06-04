import http, { gqlRequest } from "@/services/config";
import { Parser } from "@json2csv/plainjs";
import type { DatasetRecord } from "@/types/dataset";

export type CompareMode = "intersection" | "union" | "A-B" | "B-A";

export type PositionAnalysisRow = {
  position_id: string;
  resA_A: number;
  resA_C: number;
  resA_G: number;
  resA_T: number;
  resA_total: number;
  resB_A: number;
  resB_C: number;
  resB_G: number;
  resB_T: number;
  resB_total: number;
};

export type ScatterPoint = {
  name: string;
  value: [number, number];
};

type PositionAnalysisResponse =
  | { __typename: "PositionAnalysisList"; total_count: number; items: PositionAnalysisRow[]; trace_id?: string }
  | { __typename: "ErrorMessage"; message: string; code?: string };

const num = (v: unknown) => {
  const n = Number(v);
  return Number.isFinite(n) ? n : 0;
};

export const CompareService = {
  filterDatasetsBySpecies(all: DatasetRecord[], species: string) {
    return (Array.isArray(all) ? all : []).filter((d) => d.Species === species && !d.UnderConstruction);
  },

  async getPositionAnalysis(datasetA: string, datasetB: string, mode: CompareMode) {
    const query = `
      query GetPositionAnalysis($dsA: String!, $dsB: String!, $m: String!) {
        position_analysis_query(datasetA: $dsA, datasetB: $dsB, mode: $m) {
          __typename
          ... on PositionAnalysisList {
            total_count
            items {
              position_id
              resA_A resA_C resA_G resA_T resA_total
              resB_A resB_C resB_G resB_T resB_total
            }
          }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const res: any = await gqlRequest({ query, variables: { dsA: datasetA, dsB: datasetB, m: mode } });
    const data = res?.data?.position_analysis_query as PositionAnalysisResponse | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

    const tableRows: PositionAnalysisRow[] = (Array.isArray(data.items) ? data.items : []).map((r: any) => ({
      position_id: String(r?.position_id ?? ""),
      resA_A: num(r?.resA_A),
      resA_C: num(r?.resA_C),
      resA_G: num(r?.resA_G),
      resA_T: num(r?.resA_T),
      resA_total: num(r?.resA_total),
      resB_A: num(r?.resB_A),
      resB_C: num(r?.resB_C),
      resB_G: num(r?.resB_G),
      resB_T: num(r?.resB_T),
      resB_total: num(r?.resB_total),
    }));

    const chartData: ScatterPoint[] = tableRows.map((r) => ({
      name: r.position_id,
      value: [num(r.resA_total), num(r.resB_total)],
    }));

    return { tableRows, chartData, totalCount: data.total_count ?? tableRows.length, traceId: data.trace_id };
  },

  async uploadCustomCsv(file: File, mode: CompareMode) {
    const form = new FormData();
    form.append("mode", mode);
    form.append("file", file);

    const res: any = await http.post("/analysis/upload-custom", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });

    const raw = Array.isArray(res?.data) ? res.data : [];
    const tableRows: PositionAnalysisRow[] = raw.map((r: any) => ({
      position_id: String(r?.position_id ?? ""),
      resA_A: num(r?.resA_A),
      resA_C: num(r?.resA_C),
      resA_G: num(r?.resA_G),
      resA_T: num(r?.resA_T),
      resA_total: num(r?.resA_total),
      resB_A: num(r?.resB_A),
      resB_C: num(r?.resB_C),
      resB_G: num(r?.resB_G),
      resB_T: num(r?.resB_T),
      resB_total: num(r?.resB_total),
    }));

    const chartData: ScatterPoint[] = tableRows.map((r) => ({
      name: r.position_id,
      value: [num(r.resA_total), num(r.resB_total)],
    }));

    return {
      tableRows,
      chartData,
      datasetA: String(res?.datasetA ?? ""),
      datasetB: String(res?.datasetB ?? ""),
      traceId: String(res?.trace_id ?? ""),
    };
  },

  downloadCSV(data: any[], fileName = "mod2compare.csv") {
    const parser = new Parser();
    const csv = parser.parse(Array.isArray(data) ? data : []);
    const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = fileName;
    link.click();
    window.URL.revokeObjectURL(url);
  },

  getResColumns(datasetAName = "DatasetA", datasetBName = "DatasetB") {
    const fields = [
      { field: "position_id", title: "Position ID", width: 240 },
      { field: "resA_A", title: `${datasetAName} A%`, width: 110 },
      { field: "resA_C", title: `${datasetAName} C%`, width: 110 },
      { field: "resA_G", title: `${datasetAName} G%`, width: 110 },
      { field: "resA_T", title: `${datasetAName} T%`, width: 110 },
      { field: "resA_total", title: `${datasetAName} total%`, width: 140 },
      { field: "resB_A", title: `${datasetBName} A%`, width: 110 },
      { field: "resB_C", title: `${datasetBName} C%`, width: 110 },
      { field: "resB_G", title: `${datasetBName} G%`, width: 110 },
      { field: "resB_T", title: `${datasetBName} T%`, width: 110 },
      { field: "resB_total", title: `${datasetBName} total%`, width: 140 },
    ];

    return fields.map((item) => ({
      field: item.field,
      title: item.title,
      minWidth: item.width,
      sortable: true,
      showHeaderOverflow: true,
      showOverflow: true,
    }));
  },
};
