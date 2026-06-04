import strawberry

from .dataset import DatasetQuery
from .datasetEntities import DatasetEntitiesQuery
from .datasetView import DatasetViewQuery
from .datasetSummary import DatasetSummaryQuery
from .datasetPublications import DatasetPublicationsQuery
from .enzymeSummary import EnzymeSummaryQuery
from .allDiseases import AllDiseasesQuery
from .allEnzymes import AllEnzymesQuery
from .allHg38 import AllHG38Query
from .allLcms import AllLcmsQuery
from .allMm39 import AllMM39Query
from .allSce import AllSceQuery
from .allSnps import AllSnpsQuery
from .allTs import AllTsQuery
from .heatmapData import HeatmapDataQuery
from .heatmapRowOrder import HeatmapRowOrderQuery
from .modificationEntry import ModificationEntryQuery
from .modificationSummary import ModificationSummaryQuery
from .modomicsName import ModomicsNameQuery
from .modomicsSpecies import ModomicsSpeciesQuery
from .positionAnalysisQuery import PositionAnalysisQuery
from .pseudoPeak import PseudoPeakQuery
from .relatedEnzymes import RelatedEnzymesQuery
from .relatedModifications import RelatedModificationsQuery
from .relatedPublications import RelatedPublicationsQuery
from .rmpData import RmpDataQuery
from .rmpDe import RmpDeQuery
from .speciesPosition import SpeciesPositionQuery
from .tissueAnalysis import TissueAnalysisQuery
from .trnaDe import TrnaDeQuery
from .trnaEntry import TrnaEntryQuery
from .trnaReference import TrnaRefenceQuery
from .trnaView import TrnaViewQuery
from .trnaViewChart import TrnaViewChartQuery
from .trnaExpression import TrnaExpressionQuery
from .tsModifications import TsModificationsQuery

@strawberry.type
class Query(AllDiseasesQuery,AllEnzymesQuery,AllHG38Query,AllLcmsQuery,AllMM39Query,AllSceQuery, AllSnpsQuery, AllTsQuery, DatasetQuery, DatasetEntitiesQuery, DatasetPublicationsQuery, DatasetSummaryQuery, DatasetViewQuery, EnzymeSummaryQuery, HeatmapDataQuery,HeatmapRowOrderQuery, ModificationEntryQuery, ModificationSummaryQuery,ModomicsNameQuery,ModomicsSpeciesQuery, PositionAnalysisQuery, PseudoPeakQuery, RelatedEnzymesQuery, RelatedModificationsQuery,RelatedPublicationsQuery, RmpDataQuery, RmpDeQuery, SpeciesPositionQuery, TissueAnalysisQuery,TrnaDeQuery,TrnaEntryQuery, TrnaExpressionQuery, TrnaRefenceQuery, TrnaViewQuery, TrnaViewChartQuery, TsModificationsQuery):
    pass