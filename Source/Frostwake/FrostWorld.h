#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "GameFramework/Actor.h"
#include "FrostWorld.generated.h"

class UInstancedStaticMeshComponent;
class UBoxComponent;

// This rig only animates the model. UE's replicated capsule is always authoritative.
UCLASS()
class FROSTWAKE_API UFrostAvatarRig : public USceneComponent
{
    GENERATED_BODY()

public:
    UFrostAvatarRig();
    virtual void TickComponent(float DeltaTime, ELevelTick TickType,
        FActorComponentTickFunction* ThisTickFunction) override;

    UPROPERTY(Transient)
    TArray<TObjectPtr<USceneComponent>> Pivots;

private:
    float Phase = 0.f;
    float Pace = 0.f;
};

// Spawn once at the origin in each world. Only the puzzle state needs replication.
UCLASS()
class FROSTWAKE_API AFrostWorld : public AActor
{
    GENERATED_BODY()

public:
    AFrostWorld();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    void ApplyState(const int32* State);
    static USceneComponent* BuildAvatar(AActor* Host, USceneComponent* Parent, int32 Slot);

private:
    void AddSky();
    void AddPetals();

    struct FCondition
    {
        TWeakObjectPtr<USceneComponent> Group;
        TCHAR Mode;
        int32 Index;
        int32 Value;
    };
    TArray<FCondition> Conditions;

    struct FGate
    {
        TWeakObjectPtr<UBoxComponent> Block;
        int32 Bit;
    };
    TArray<FGate> Gates;
    int32 OpenGates = -1;

    struct FWalker
    {
        TWeakObjectPtr<USceneComponent> Joint;
        FVector Center;
        FVector Along;
        double Heading;
        double Rate;
        double Phase;
        double Swing;
    };
    TArray<FWalker> Walkers;
    void AnimateCitizens();

    UPROPERTY(Transient)
    TObjectPtr<USceneComponent> Cars;

    UPROPERTY(Transient)
    TObjectPtr<UInstancedStaticMeshComponent> Petals;

    TArray<FVector> PetalSeeds;
    TArray<FTransform> PetalTransforms;
    float CarProgress = 0.f;
    float CarTarget = 0.f;
};
