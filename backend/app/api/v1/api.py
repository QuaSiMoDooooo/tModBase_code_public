# 文件路径: app/api/v1/api.py
from fastapi import APIRouter
# 这里导入你之前写的那个 data_view_router
from app.api.data_view_router import router as data_router 
from app.api.data_entry_router import router as data_entry_router
from app.api.modomics_name_router import router as modomics_name_router
from app.api.modomics_species_router import router as modomics_species_router
from app.api.data_entry_summary_router import router as data_entry_summary_router
from app.api.modification_entry_router import router as modification_entry_router
from app.api.modification_summary_router import router as modification_summary_router
from app.api.enzyme_router import router as enzyme_router
from app.api.enzyme_summary_router import router as enzyme_summary_router
from app.api.related_enzyme_router import router as related_enzyme_router
from app.api.related_modification_router import router as related_modification_router
from app.api.trna_expression_router import router as trna_expression_router
from app.api.position_router import router as position_router
from app.api.hg38_router import router as hg38_router
from app.api.sce_router import router as sce_router
from app.api.mm39_router import router as mm39_router
from app.api.ts_router import router as ts_router
from app.api.ts_modification_router import router as ts_modification_router
from app.api.disease_router import router as disease_router
from app.api.lcms_router import router as lcms_router
from app.api.trna_view_chart_router import router as trna_view_chart_router
from app.api.tissue_router import router as tissue_router
from app.api.trna_entity_router import router as trna_entity_router
from app.api.heatmap_row_order_router import router as heatmap_row_order_router
from app.api.heatmap_data_router import router as heatmap_data_router
from app.api.snp_router import router as snp_router
from app.api.publication_router import router as publication_router
from app.api.dataset_publication import router as dataset_publication_router
from app.api.rmp_router import router as rmp_router
from app.api.reference_hg38_mm39_sce_router import router as reference_hg38_mm39_sce_router
from app.api.trna_view_dataset_name_router import router as trna_view_dataset_name_router
from app.api.dataset_views_router import router as dataset_views_router
from app.api.trna_de_router import router as trna_de_router
from app.api.rmp_de_router import router as rmp_de_router
from app.api.upload_router import router as uploader_router
from app.api.position_union_inter_ab_ba_router import router as position_union_inter_ab_ba_router
from app.api.pseudo_peak_router import router as pseudo_peak_router
from app.api.uploader_uuid_router import router as uploader_uuid_router
from app.api.collect_log import router as collect_log_router

api_router = APIRouter()

# 把不同的业务路由挂载进来
api_router.include_router(data_router)
api_router.include_router(data_entry_router)
api_router.include_router(modomics_name_router)
api_router.include_router(modomics_species_router)
api_router.include_router(data_entry_summary_router)
api_router.include_router(modification_entry_router)
api_router.include_router(modification_summary_router)
api_router.include_router(enzyme_router)
api_router.include_router(enzyme_summary_router)
api_router.include_router(related_enzyme_router)
api_router.include_router(related_modification_router)
api_router.include_router(trna_expression_router)
api_router.include_router(position_router)
api_router.include_router(hg38_router)
api_router.include_router(sce_router)
api_router.include_router(mm39_router)
api_router.include_router(ts_router)
api_router.include_router(ts_modification_router)
api_router.include_router(disease_router)
api_router.include_router(lcms_router)
api_router.include_router(trna_view_chart_router)
api_router.include_router(tissue_router)
api_router.include_router(trna_entity_router)
api_router.include_router(heatmap_row_order_router)
api_router.include_router(heatmap_data_router)
api_router.include_router(snp_router)
api_router.include_router(publication_router)
api_router.include_router(dataset_publication_router)
api_router.include_router(rmp_router)
api_router.include_router(reference_hg38_mm39_sce_router)
api_router.include_router(trna_view_dataset_name_router)
api_router.include_router(dataset_views_router)
api_router.include_router(trna_de_router)
api_router.include_router(rmp_de_router)
api_router.include_router(uploader_router)
api_router.include_router(position_union_inter_ab_ba_router)
api_router.include_router(pseudo_peak_router)
api_router.include_router(uploader_uuid_router)
api_router.include_router(collect_log_router)