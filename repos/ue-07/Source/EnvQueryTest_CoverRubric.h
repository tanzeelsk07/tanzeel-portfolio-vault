#pragma once
#include "CoreMinimal.h"
#include "EnvironmentQuery/EnvQueryTest.h"
#include "EnvQueryTest_CoverRubric.generated.h"

UCLASS()
class UEnvQueryTest_CoverRubric : public UEnvQueryTest
{
    GENERATED_BODY()
public:
    UPROPERTY(EditDefaultsOnly, Category="Cover|Example") float ThreatWeight = 0.50f;
    UPROPERTY(EditDefaultsOnly, Category="Cover|Example") float DistanceWeight = 0.30f;
    UPROPERTY(EditDefaultsOnly, Category="Cover|Example") float FlankWeight = 0.20f;

    virtual void RunTest(FEnvQueryInstance& QueryInstance) const override;
};
