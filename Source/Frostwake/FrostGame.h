#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/HUD.h"
#include "FrostGame.generated.h"

class AFrostWorld;
class UCameraComponent;
class USoundWaveProcedural;
class UAudioComponent;

UCLASS()
class AFrostMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    AFrostMode();
    virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
    virtual void PreLogin(const FString& Options, const FString& Address,
        const FUniqueNetIdRepl& UniqueId, FString& ErrorMessage) override;
    virtual void HandleStartingNewPlayer_Implementation(APlayerController* NewPlayer) override;
    virtual void Logout(AController* Exiting) override;
    bool bResumeWatch = false;
private:
    TWeakObjectPtr<APlayerController> Wardens[2];
    int32 ActiveSeats() const;
};

UCLASS()
class AFrostState : public AGameStateBase
{
    GENERATED_BODY()
public:
    AFrostState();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    UPROPERTY(Replicated) TArray<int32> Gears;
    UPROPERTY(Replicated) int32 Online = 0;
    void CheckpointIfChanged();
    bool bSaveFailed = false;
private:
    UPROPERTY() TObjectPtr<AFrostWorld> Fortress;
    float Clock = 0;
    int32 WatchSeed = 0;
    int32 LastMask = 0;
    int32 LastCars = 0;
    double RetryAt = 0.;
};

UCLASS()
class AFrostWarden : public ACharacter
{
    GENERATED_BODY()
public:
    AFrostWarden();
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    UPROPERTY(ReplicatedUsing=ShowCoat) int32 Slot = -1;
    UFUNCTION() void ShowCoat();
    UFUNCTION(Server,Reliable) void Operate(int32 Id, int32 Direction);
    UFUNCTION(Client,Reliable) void Notice(const FString& Message);

    int32 Aim() const;
    bool bChart = false;
    FString Note;
    float NoteTime = 0;
private:
    UPROPERTY() TObjectPtr<UCameraComponent> Eyes;
    UPROPERTY() TObjectPtr<USceneComponent> Feet;
    UPROPERTY() TObjectPtr<USceneComponent> Coat;
    UPROPERTY() TObjectPtr<USoundWaveProcedural> Wave;
    UPROPERTY() TObjectPtr<UAudioComponent> Speaker;
    int32 LastBell = -1;
    int32 LastBits = -1;
    float Cadence = 0;
    double LastUse = -10.;
    double LastRecall = -10.;
    float Stride = 0;
    void Walk(float Value);
    void Strafe(float Value);
    void Turn(float Value);
    void Look(float Value);
    void Use();
    void Reverse();
    void Map();
    void Sound(float Hz);
};

UCLASS()
class AFrostHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;
private:
    FString Address;
    bool bGerman = false;
    bool bReadLanguage = false;
    mutable TMap<FString,FString> Translations;
    FString Localize(const FString& Source) const;
    void LabelRaw(const FString& Text, float X, float Y, float Scale, FLinearColor Color, bool Center = false, float MaxWidth = 0.f);
    bool bJoining = false;
    bool bCheckedSave = false;
    int32 SavedCount = 0;
    double JoinTime = -100;
    double BriefUntil = 0.;
    int32 LastChapter = 0;
    int32 Selection = -1;
    int32 Tracking = -1;
    void Paragraph(const FString& Text, float X, float Y, float Width, float Scale, FLinearColor Color);
    void Diamond(float X, float Y, float Size, FLinearColor Color);
    void Lobby(APlayerController* PC, float W, float H);
    void Chart(const AFrostWarden* Me, const AFrostState* GS, float W, float H);
    void Label(const FString& Text, float X, float Y, float Scale, FLinearColor Color, bool Center = false);
    void Panel(const FString& Title, const FString& Text, float ScreenWidth, float Bottom);
};
