#pragma once

#include "CoreMinimal.h"
#include "EnvironmentQuery/EnvQueryTest.h"
#include "EnvQueryTest_CoverRubric.generated.h"

UCLASS()
class COMBATARCHITECTURE_API UEnvQueryTest_CoverRubric : public UEnvQueryTest
{
    GENERATED_BODY()

public:
    UPROPERTY(EditDefaultsOnly, Category = "AI|Cover", meta = (ClampMin = "0.0", ClampMax = "1.0"))
    float ThreatWeight = 0.50f;

    UPROPERTY(EditDefaultsOnly, Category = "AI|Cover", meta = (ClampMin = "0.0", ClampMax = "1.0"))
    float DistanceWeight = 0.30f;

    UPROPERTY(EditDefaultsOnly, Category = "AI|Cover", meta = (ClampMin = "0.0", ClampMax = "1.0"))
    float FlankWeight = 0.20f;

    virtual void RunTest(FEnvQueryInstance& QueryInstance) const override;
};
