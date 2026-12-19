#include "FrostGame.h"
#include "FrostLayout.h"
#include "FrostRules.h"
#include "FrostWorld.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InputComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "Sound/SoundWaveProcedural.h"

namespace
{
    FVector StartPoint(int32 Index) { return FVector(-4000,Index ? 100 : -100,100); }
    const FLinearColor Paper(.91f,.9f,.80f);
    const FLinearColor Amber(1.f,.63f,.24f);
    const FLinearColor Jade(.37f,.94f,.86f);
    const FLinearColor Ink(.009f,.022f,.038f,.94f);
    FString CoatName(int32 Slot) { return Slot == 0 ? TEXT("EMBER") : TEXT("FROST"); }
    FLinearColor Tint(int32 Slot) { return Slot == 0 ? Amber : Jade; }
}

AFrostMode::AFrostMode()
{
    GameStateClass = AFrostState::StaticClass();
    DefaultPawnClass = AFrostWarden::StaticClass();
    HUDClass = AFrostHUD::StaticClass();
    bStartPlayersAsSpectators = false;
}

void AFrostMode::PreLogin(const FString& Options, const FString& Address, const FUniqueNetIdRepl& UniqueId, FString& ErrorMessage)
{
    Super::PreLogin(Options, Address, UniqueId, ErrorMessage);
    if (Wardens[0].IsValid() && Wardens[1].IsValid())
        ErrorMessage = TEXT("Both wardens are already on duty.");
}

void AFrostMode::HandleStartingNewPlayer_Implementation(APlayerController* NewPlayer)
{
    if (!NewPlayer || NewPlayer->GetPawn()) return;
    const int32 Seat = Wardens[0].IsValid() ? 1 : 0;
    if (Wardens[Seat].IsValid()) { NewPlayer->ClientReturnToMainMenuWithTextReason(FText::FromString(TEXT("Full"))); return; }
    Wardens[Seat] = NewPlayer;
    FActorSpawnParameters Params;
    Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
    AFrostWarden* W = GetWorld()->SpawnActor<AFrostWarden>(AFrostWarden::StaticClass(), StartPoint(Seat), FRotator::ZeroRotator, Params);
    if (!W) { Wardens[Seat].Reset(); return; }
    W->Slot = Seat;
    W->ShowCoat();
    NewPlayer->Possess(W);
    NewPlayer->SetControlRotation(FRotator::ZeroRotator);
    if (AFrostState* GS = GetWorld()->GetGameState<AFrostState>())
    {
        ++GS->Online;
        GS->ForceNetUpdate();
    }
}

void AFrostMode::Logout(AController* Exiting)
{
    for (int32 i=0; i<2; i++)
    {
        if (Wardens[i].Get() != Exiting) continue;
        Wardens[i].Reset();
        if (AFrostState* GS = GetWorld()->GetGameState<AFrostState>())
        {
            GS->Online = FMath::Max(GS->Online-1,0);
            Frost::leave(GS->Gears.GetData(),i);
            GS->ForceNetUpdate();
        }
    }
    Super::Logout(Exiting);
}

AFrostState::AFrostState()
{
    PrimaryActorTick.bCanEverTick = true;
    SetNetUpdateFrequency(15);
    Gears.SetNumZeroed(Frost::Size);
}
void AFrostState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFrostState,Gears);
    DOREPLIFETIME(AFrostState,Online);
}
void AFrostState::BeginPlay()
{
    Super::BeginPlay();
    if (HasAuthority()) Frost::reset(Gears.GetData(),FMath::RandRange(1,1000000));
    Fortress = GetWorld()->SpawnActor<AFrostWorld>();
    if (Fortress && Gears.Num()==Frost::Size) Fortress->ApplyState(Gears.GetData());
}
void AFrostState::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (Gears.Num()!=Frost::Size) return;
    Clock += FMath::Min(DeltaSeconds,.5f);
    if (Clock < .1f) return;
    do
    {
        if (HasAuthority() && Online==2) Frost::tick(Gears.GetData());
        Clock -= .1f;
    } while (Clock >= .1f);
    if (Fortress) Fortress->ApplyState(Gears.GetData());
}

AFrostWarden::AFrostWarden()
{
    PrimaryActorTick.bCanEverTick = true;
    bReplicates = true;
    bUseControllerRotationYaw = true;
    GetCapsuleComponent()->InitCapsuleSize(34,91);
    // Wardens may pass on narrow paths. Solid scenery still blocks both capsules.
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
    GetCharacterMovement()->MaxWalkSpeed = 600;
    GetCharacterMovement()->MaxStepHeight = 18;
    GetCharacterMovement()->MaxAcceleration = 4000;
    GetCharacterMovement()->BrakingDecelerationWalking = 4000;
    GetCharacterMovement()->bCanWalkOffLedges = false;
    Eyes = CreateDefaultSubobject<UCameraComponent>(TEXT("Eyes"));
    Eyes->SetupAttachment(GetCapsuleComponent());
    Eyes->SetRelativeLocation(FVector(0,0,71));
    Eyes->bUsePawnControlRotation = true;
    Eyes->FieldOfView = 94;
    Feet = CreateDefaultSubobject<USceneComponent>(TEXT("Boots"));
    Feet->SetupAttachment(GetCapsuleComponent());
    Feet->SetRelativeLocation(FVector(0,0,-91));
    Speaker = CreateDefaultSubobject<UAudioComponent>(TEXT("Chimes"));
    Speaker->SetupAttachment(GetCapsuleComponent());
    Speaker->bAutoActivate = false;
}

void AFrostWarden::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFrostWarden,Slot);
}

void AFrostWarden::BeginPlay()
{
    Super::BeginPlay();
    ShowCoat();
}

void AFrostWarden::ShowCoat()
{
    if (!Coat && Slot>=0 && Slot<2 && Feet->IsRegistered() && GetNetMode()!=NM_DedicatedServer)
        Coat = AFrostWorld::BuildAvatar(this,Feet,Slot);
}

void AFrostWarden::SetupPlayerInputComponent(UInputComponent* Input)
{
    Super::SetupPlayerInputComponent(Input);
    Input->BindAxis("Walk", this, &AFrostWarden::Walk);
    Input->BindAxis("Strafe", this, &AFrostWarden::Strafe);
    Input->BindAxis("Turn", this, &AFrostWarden::Turn);
    Input->BindAxis("Look", this, &AFrostWarden::Look);
    Input->BindKey(EKeys::E,IE_Pressed,this,&AFrostWarden::Use);
    Input->BindKey(EKeys::Q,IE_Pressed,this,&AFrostWarden::Reverse);
    Input->BindKey(EKeys::LeftMouseButton,IE_Pressed,this,&AFrostWarden::Use);
    Input->BindKey(EKeys::M,IE_Pressed,this,&AFrostWarden::Map);
    Input->BindKey(EKeys::Tab,IE_Pressed,this,&AFrostWarden::Map);
}

void AFrostWarden::Walk(float V) { if (GetNetMode()!=NM_Standalone) AddMovementInput(GetActorForwardVector(),V); }
void AFrostWarden::Strafe(float V) { if (GetNetMode()!=NM_Standalone) AddMovementInput(GetActorRightVector(),V); }
void AFrostWarden::Turn(float V) { if (GetNetMode()!=NM_Standalone) AddControllerYawInput(V); }
void AFrostWarden::Look(float V) { if (GetNetMode()!=NM_Standalone) AddControllerPitchInput(V); }
void AFrostWarden::Map() { bChart = !bChart; }
void AFrostWarden::Use() { const int32 Id=Aim(); if (!bChart && Id>0) Operate(Id,1); }
void AFrostWarden::Reverse() { const int32 Id=Aim(); if (!bChart && Id>0) Operate(Id,-1); }

int32 AFrostWarden::Aim() const
{
    double Best = 10000;
    int32 Chosen = -1;
    const FVector LookAt = GetControlRotation().Vector().GetSafeNormal2D();
    for (const auto& P : FrostLayout::All)
    {
        const FVector D = FVector(P.Y,P.X,P.Z)*100 - GetActorLocation();
        const double Range = D.Size2D();
        const double Cos = FVector::DotProduct(D.GetSafeNormal2D(),LookAt);
        const double Score = Range + (1.-Cos)*350;
        if (Range<=255 && Cos>.66 && Score<Best) { Best=Score; Chosen=P.Id; }
    }
    return Chosen;
}

void AFrostWarden::Operate_Implementation(int32 Id, int32 Direction)
{
    AFrostState* GS = GetWorld()->GetGameState<AFrostState>();
    if (!GS || Slot<0 || Slot>1 || GS->Gears.Num()!=Frost::Size || (Direction!=1 && Direction!=-1)) return;
    if (GetWorld()->GetTimeSeconds()-LastUse < .06f || Id<1) return;
    LastUse = GetWorld()->GetTimeSeconds();
    for (const auto& P : FrostLayout::All)
    {
        if (P.Id != Id) continue;
        if (FVector::Dist2D(GetActorLocation(),FVector(P.Y,P.X,P.Z)*100)>300) return;
        if (GS->Online<2 && Id>7) { Notice(TEXT("Waiting for the second warden.")); return; }
        const int32 Result = Frost::act(GS->Gears.GetData(),Slot,Id,Direction);
        GS->ForceNetUpdate();
        Notice(UTF8_TO_TCHAR(Frost::feedback(Result)));
        return;
    }
}
void AFrostWarden::Notice_Implementation(const FString& Message)
{
    Note = Message;
    NoteTime = 4.5f;
    Sound(176);
}
void AFrostWarden::Sound(float Hz)
{
    if (!Wave)
    {
        Wave = NewObject<USoundWaveProcedural>(this);
        Wave->SetSampleRate(24000);
        Wave->NumChannels = 1;
        Wave->Duration = INDEFINITELY_LOOPING_DURATION;
        Speaker->SetSound(Wave);
    }
    if (!Speaker->IsPlaying()) Speaker->Play();
    Wave->ResetAudio();
    TArray<int16> Data;
    const int32 Count = Hz==176 ? 3000 : 36000;
    Data.SetNumUninitialized(Count);
    for (int32 i=0; i<Count; ++i)
    {
        const float T = float(i)/24000;
        const float Phase = 2.f*PI*Hz*T;
        const float Env = FMath::Min(1.f,500*T)*FMath::Exp(-6.f*i/Count);
        Data[i] = int16(Env*(6200*FMath::Sin(Phase)+1800*FMath::Sin(2.013f*Phase)+1300*FMath::Sin(3.8f*Phase)));
    }
    Wave->QueueAudio(reinterpret_cast<const uint8*>(Data.GetData()),Data.Num()*2);
}

void AFrostWarden::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (HasAuthority() && (GetActorLocation().Z < -50 || FMath::Abs(GetActorLocation().X)>6000 || FMath::Abs(GetActorLocation().Y)>6700))
    {
        if (GetWorld()->GetTimeSeconds()-LastRecall>1.f && Slot>=0)
        {
            LastRecall = GetWorld()->GetTimeSeconds();
            TeleportTo(StartPoint(Slot),FRotator::ZeroRotator);
        }
    }
    if (!IsLocallyControlled()) return;
    NoteTime -= DeltaSeconds;
    Cadence += DeltaSeconds*GetVelocity().Size2D()*.017f;
    Stride = FMath::FInterpTo(Stride, FMath::Min(1.f,float(GetVelocity().Size2D()/600)),DeltaSeconds,10.f);
    Eyes->SetRelativeLocation(FVector(0,0,71+Stride*1.4f*FMath::Sin(Cadence*2)));
    AFrostState* GS = GetWorld()->GetGameState<AFrostState>();
    if (!GS || GS->Gears.Num()!=Frost::Size) return;
    const int32* S = GS->Gears.GetData();
    if (LastBell>=0 && S[4]!=LastBell && S[3]>=21 && S[3]<=24)
    {
        constexpr float Frequencies[] = { 220,277.18f,329.63f,440 };
        Sound(Frequencies[S[3]-21]);
    }
    if (LastBits>=0 && S[0]!=LastBits) Sound(659.25f);
    LastBell=S[4];
    LastBits=S[0];
}
