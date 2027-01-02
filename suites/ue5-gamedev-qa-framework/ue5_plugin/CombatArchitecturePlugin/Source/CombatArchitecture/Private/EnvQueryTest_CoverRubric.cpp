#include "EnvQueryTest_CoverRubric.h"
#include "EnvironmentQuery/Items/EnvQueryItemType_Point.h"

void UEnvQueryTest_CoverRubric::RunTest(FEnvQueryInstance& QueryInstance) const
{
    const float WeightSum = FMath::Max(KINDA_SMALL_NUMBER, ThreatWeight + DistanceWeight + FlankWeight);
    for (FEnvQueryInstance::ItemIterator It(this, QueryInstance); It; ++It)
    {
        const FVector Pt = GetItemLocation(QueryInstance, It.GetIndex());
        const float ThreatExposure = 1.0f - FMath::Clamp(Pt.Size2D() / 2400.f, 0.f, 1.f);
        const float DistScore = 1.0f - FMath::Clamp(FVector::Dist2D(Pt, FVector::ZeroVector) / 1800.f, 0.f, 1.f);
        const float FlankScore = 0.5f + 0.5f * FMath::Abs(Pt.GetSafeNormal2D().Y);
        const float Combined = (
            ThreatWeight * (1.f - ThreatExposure) +
            DistanceWeight * DistScore +
            FlankWeight * FlankScore
        ) / WeightSum;
        It.SetScore(TestPurpose, FilterType, Combined, 0.f, 1.f);
    }
}
