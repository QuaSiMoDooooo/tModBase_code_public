// src/utils/export.ts
import { Parser } from '@json2csv/plainjs';
import { tracker } from './tracker'; // 预留的埋点工具

/**
 * 通用 CSV 导出工具
 * @param dataList 原始数据数组
 * @param fileName 文件名
 */
export const exportToCSV = (dataList: any[], fileName: string = 'data.csv') => {
  if (!dataList?.length) return;

  try {
    const parser = new Parser();
    const csvContent = parser.parse(dataList);
    
    // 加上 BOM 头防止 Excel 打开中文乱码
    const BOM = "\uFEFF";
    const blob = new Blob([BOM + csvContent], { type: 'text/csv;charset=utf-8;' });
    
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = fileName;
    document.body.appendChild(link);
    link.click();
    
    // [埋点切入点]：记录用户下载了哪个文件，包含多少条数据
    tracker.trackEvent('data_download', { 
      fileName, 
      count: dataList.length,
      timestamp: new Date().toISOString()
    });

    setTimeout(() => {
      URL.revokeObjectURL(url);
      document.body.removeChild(link);
    }, 100);
  } catch (err) {
    console.error("Export Error:", err);
  }
};
