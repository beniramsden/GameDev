#include "FrostGame.h"
#include "FrostLayout.h"
#include "FrostCheckpoint.h"
#include "EngineUtils.h"
#include "Engine/Font.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/Crc.h"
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
#include "GameFramework/PlayerStart.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "Sound/SoundWaveProcedural.h"

namespace
{
    // The slot belongs to the listen host. Check exact size and CRC before
    // restoring validated results into a fresh campaign with the same seed.
    const TCHAR* const WatchSlot = TEXT("FrostwakeVespera");
    struct FWatchRecord
    {
        int32 Format;
        int32 Seed;
        int32 State[Frost::Size];
        uint32 Checksum;
    };
    static_assert(sizeof(FWatchRecord) == (Frost::Size+3)*sizeof(int32), "Unexpected save layout");

    uint32 WatchChecksum(const FWatchRecord& Data)
    {
        return FCrc::MemCrc32(&Data, int32(sizeof(FWatchRecord)-sizeof(uint32)));
    }

    bool ReadWatch(int32* Data, int32& Seed)
    {
        TArray<uint8> Bytes;
        if (!UGameplayStatics::LoadDataFromSlot(Bytes,WatchSlot,0) ||
            Bytes.Num()!=int32(sizeof(FWatchRecord))) return false;
        FWatchRecord Record;
        FMemory::Memcpy(&Record,Bytes.GetData(),sizeof(Record));
        if (Record.Format!=Frost::Checkpoint::Format || Record.Checksum!=WatchChecksum(Record) ||
            !Frost::Checkpoint::copyFinished(Data,Record.State,Record.Seed)) return false;
        Seed=Record.Seed;
        return true;
    }

    bool WriteWatch(const int32* Data, int32 Seed)
    {
        FWatchRecord Record{};
        Record.Format=Frost::Checkpoint::Format;
        Record.Seed=Seed;
        if (!Frost::Checkpoint::copyFinished(Record.State,Data,Seed)) return false;
        Record.Checksum=WatchChecksum(Record);
        TArray<uint8> Bytes;
        Bytes.Append(reinterpret_cast<const uint8*>(&Record),int32(sizeof(Record)));
        return UGameplayStatics::SaveDataToSlot(Bytes,WatchSlot,0);
    }

    void Positions(UWorld* World, float* XY)
    {
        for (TActorIterator<AFrostWarden> It(World); It; ++It)
        {
            const int32 K = It->Slot;
            if (K != 0 && K != 1) continue;
            XY[2*K]=float(It->GetActorLocation().Y*.01);
            XY[2*K+1]=float(It->GetActorLocation().X*.01);
        }
    }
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

void AFrostMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
    Super::InitGame(MapName, Options, ErrorMessage);
    bResumeWatch = UGameplayStatics::HasOption(Options,TEXT("ResumeWatch"));
    // Entry is an empty engine map. Login asks the world for a PlayerStart
    // before HandleStartingNewPlayer assigns the two deterministic seats.
    FActorSpawnParameters Params;
    Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    for (int32 Seat = 0; Seat < 2; ++Seat)
    {
        GetWorld()->SpawnActor<APlayerStart>(APlayerStart::StaticClass(),
            StartPoint(Seat), FRotator::ZeroRotator, Params);
    }
}

int32 AFrostMode::ActiveSeats() const
{
    return int32(Wardens[0].IsValid()) + int32(Wardens[1].IsValid());
}

void AFrostMode::PreLogin(const FString& Options, const FString& Address, const FUniqueNetIdRepl& UniqueId, FString& ErrorMessage)
{
    Super::PreLogin(Options, Address, UniqueId, ErrorMessage);
    if (ErrorMessage.IsEmpty() && ActiveSeats() == 2)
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
    if (!W)
    {
        Wardens[Seat].Reset();
        NewPlayer->ClientReturnToMainMenuWithTextReason(FText::FromString(TEXT("Unable to spawn a warden.")));
        return;
    }
    W->Slot = Seat;
    W->ShowCoat();
    NewPlayer->Possess(W);
    NewPlayer->SetControlRotation(FRotator::ZeroRotator);
    if (AFrostState* GS = GetWorld()->GetGameState<AFrostState>())
    {
        GS->Online = ActiveSeats();
        GS->ForceNetUpdate();
    }
}

void AFrostMode::Logout(AController* Exiting)
{
    for (int32 i=0; i<2; i++)
    {
        // A controller may already be pending destruction during Logout.
        if (!Exiting || Wardens[i].Get(true) != Exiting) continue;
        Wardens[i].Reset();
        if (AFrostState* GS = GetWorld()->GetGameState<AFrostState>())
        {
            GS->Online = ActiveSeats();
            if (GS->Gears.Num() == Frost::Size)
                Frost::Campaign::disconnect(GS->Gears.GetData(),i);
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
    if (HasAuthority())
    {
        const AFrostMode* Mode=GetWorld()->GetAuthGameMode<AFrostMode>();
        const bool bResume=GetNetMode()==NM_ListenServer && Mode && Mode->bResumeWatch;
        if (bResume && ReadWatch(Gears.GetData(),WatchSeed))
        {
            LastMask=Gears[0];
            LastCars=Gears[6];
        }
        else
        {
            bSaveFailed=bResume;
            WatchSeed=FMath::RandRange(1,1000000);
            Frost::Campaign::start(Gears.GetData(),WatchSeed);
        }
        ForceNetUpdate();
    }
    Fortress = GetWorld()->SpawnActor<AFrostWorld>();
    if (Fortress && Gears.Num()==Frost::Size) Fortress->ApplyState(Gears.GetData());
}
void AFrostState::CheckpointIfChanged()
{
    if (!HasAuthority() || GetNetMode()!=NM_ListenServer || Gears.Num()!=Frost::Size ||
        !Gears[0] || (LastMask==Gears[0] && LastCars==Gears[6])) return;
    // At most one small write per restored system or safely secured car.
    LastMask=Gears[0];
    LastCars=Gears[6];
    bSaveFailed=!WriteWatch(Gears.GetData(),WatchSeed);
}
void AFrostState::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (Gears.Num()!=Frost::Size) return;
    Clock += FMath::Min(DeltaSeconds,.5f);
    if (Clock < .1f) return;
    float XY[4] = {};
    if (HasAuthority() && Online==2) Positions(GetWorld(),XY);
    do
    {
        if (HasAuthority() && (Online==2 || (Gears[0]&Frost::Rescue))) Frost::Campaign::advance(Gears.GetData(), XY);
        Clock -= .1f;
    } while (Clock >= .1f);
    CheckpointIfChanged();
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
        const double Cos = Range<29. ? 1. : FVector::DotProduct(D.GetSafeNormal2D(),LookAt);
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
        const FVector Offset=FVector(P.Y,P.X,P.Z)*100-GetActorLocation();
        if (Offset.Size2D()>32 && FVector::DotProduct(Offset.GetSafeNormal2D(),GetControlRotation().Vector().GetSafeNormal2D()) < .25) return;
        float XY[4] = {};
        Positions(GetWorld(),XY);
        const char* Result = Frost::Campaign::operate(GS->Gears.GetData(),Slot,Id,Direction,XY);
        GS->CheckpointIfChanged();
        GS->ForceNetUpdate();
        Notice(UTF8_TO_TCHAR(Result));
        return;
    }
}
void AFrostWarden::Notice_Implementation(const FString& Message)
{
    if (Message.IsEmpty()) return;
    Note = Message;
    NoteTime = 4.5f;
    if (Note.Len()>0) Sound(176);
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
    Cadence += DeltaSeconds*float(GetVelocity().Size2D())*.017f;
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

void AFrostHUD::Label(const FString& Text, float X, float Y, float Scale, FLinearColor Color, bool Center)
{
    UFont* Font=GEngine->GetMediumFont();
    if (Center)
    {
        float Width=0,Height=0;
        GetTextSize(Text,Width,Height,Font,Scale);
        X-=Width*.5f;
    }
    DrawText(Text,FLinearColor(0,0,0,.75f),X+1,Y+1,Font,Scale);
    DrawText(Text,Color,X,Y,Font,Scale);
}

void AFrostHUD::Panel(const FString& Title,const FString& Text,float ScreenWidth,float Bottom)
{
    const float S=FMath::Clamp(FMath::Min(Canvas->SizeY/840.f,ScreenWidth/1340.f),.55f,2.6f);
    TArray<FString> Lines;
    Text.ParseIntoArrayLines(Lines,false);
    const float Height=(67.f+Lines.Num()*24.f)*S;
    const float X=ScreenWidth*.5f, Y=Bottom-Height;
    DrawRect(Ink,X-346*S,Y,692*S,Height);
    DrawRect(Amber,X-346*S,Y,692*S,2*S);
    Label(Title,X,Y+12*S,1.43f*S,Amber,true);
    for (int32 k=0;k<Lines.Num();k++)
        Label(Lines[k],X,Y+(45+24*k)*S,1.1f*S,Paper,true);
}

void AFrostHUD::Lobby(APlayerController* PC,float W,float H)
{
    const float S=FMath::Min(W/1280,H/720);
    DrawRect(FLinearColor(.012,.025,.032,.57),0,0,W,H);
    const float X=W*.5f, Y=H*.45f;
    DrawRect(Ink,X-347*S,Y-183*S,694*S,424*S);
    DrawRect(Amber,X-347*S,Y-183*S,694*S,S*2);
    Label(TEXT("V E S P E R A     /     T H E   L A S T   C R O S S I N G"),X,Y-144*S,S,Amber,true);
    Label(TEXT("F R O S T W A K E"),X,Y-99*S,3.05f*S,Paper,true);
    Label(TEXT("Twenty-six names. Twenty-seven voices."),X,Y-22*S,1.27f*S,Paper,true);
    if (!bJoining)
    {
        if (!bCheckedSave)
        {
            bCheckedSave=true;
            int32 Progress[Frost::Size], Seed=0;
            if (UGameplayStatics::DoesSaveGameExist(WatchSlot,0))
                SavedCount=ReadWatch(Progress,Seed) ? Frost::Campaign::count(Progress[0]) : -1;
        }
        Label(TEXT("[ H ]    Host a new expedition"),X,Y+26*S,1.36f*S,Amber,true);
        Label(TEXT("[ J ]    Join by IPv4 address"),X,Y+68*S,1.36f*S,Paper,true);
        if (SavedCount>0)
        {
            Label(FString::Printf(TEXT("[ R ]    Resume as host   /   %d of 12"),SavedCount),X,Y+110*S,1.36f*S,Jade,true);
            Label(TEXT("A new expedition replaces this save after its first repair."),X,Y+152*S,.91f*S,Paper,true);
        }
        else if (SavedCount<0)
            Label(TEXT("Checkpoint unreadable. Start a new expedition."),X,Y+123*S,S,Amber,true);
        else
            Label(TEXT("The host saves each repair automatically."),X,Y+123*S,S,Paper,true);
        Label(TEXT("Two wardens   /   UDP 7777   /   [ Esc ] Quit"),X,Y+194*S,S,Jade,true);
        if (PC->WasInputKeyJustPressed(EKeys::H))
            UGameplayStatics::OpenLevel(this,FName(TEXT("/Engine/Maps/Entry")),true,TEXT("listen"));
        else if (SavedCount>0 && PC->WasInputKeyJustPressed(EKeys::R))
            UGameplayStatics::OpenLevel(this,FName(TEXT("/Engine/Maps/Entry")),true,TEXT("listen?ResumeWatch"));
        else if (PC->WasInputKeyJustPressed(EKeys::J)) bJoining=true;
        else if (PC->WasInputKeyJustPressed(EKeys::Escape))
            UKismetSystemLibrary::QuitGame(this,PC,EQuitPreference::Quit,false);
        return;
    }
    const FKey Keys[]={EKeys::Zero,EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine};
    const FKey Pad[]={EKeys::NumPadZero,EKeys::NumPadOne,EKeys::NumPadTwo,EKeys::NumPadThree,EKeys::NumPadFour,EKeys::NumPadFive,EKeys::NumPadSix,EKeys::NumPadSeven,EKeys::NumPadEight,EKeys::NumPadNine};
    for (int32 k=0;k<10 && Address.Len()<15;k++)
        if (PC->WasInputKeyJustPressed(Keys[k]) || PC->WasInputKeyJustPressed(Pad[k])) Address+=FString::FromInt(k);
    if (Address.Len()<15 && (PC->WasInputKeyJustPressed(EKeys::Period) || PC->WasInputKeyJustPressed(EKeys::Decimal))) Address+=TEXT(".");
    if (PC->WasInputKeyJustPressed(EKeys::BackSpace) && !Address.IsEmpty()) Address.LeftChopInline(1);
    if (PC->WasInputKeyJustPressed(EKeys::Escape)) bJoining=false;
    TArray<FString> Octets;
    Address.ParseIntoArray(Octets,TEXT("."),false);
    bool Valid=Octets.Num()==4;
    for (const FString& O: Octets) Valid &= !O.IsEmpty() && O.Len()<=3 && FCString::Atoi(*O)<=255;
    const bool Waiting=GetWorld()->GetTimeSeconds()-JoinTime<12;
    Label(TEXT("Type the host's IPv4 address"),X,Y+40*S,1.05f*S,Paper,true);
    Label(Address+TEXT("_"),X,Y+80*S,1.9f*S,Amber,true);
    Label(Waiting?TEXT("Connecting..."):TEXT("[ Enter ] Connect      [ Esc ] Back"),X,Y+164*S,S,Valid?Jade:Paper,true);
    if (!Waiting && Valid && PC->WasInputKeyJustPressed(EKeys::Enter))
    {
        JoinTime=GetWorld()->GetTimeSeconds();
        PC->ClientTravel(Address+TEXT(":7777"),TRAVEL_Absolute);
    }
}

void AFrostHUD::Chart(const AFrostWarden* Me,const AFrostState* GS,float W,float H)
{
    const float S=FMath::Min(W/1280,H/760);
    const float X=W*.5f, Y=H*.5f;
    DrawRect(Ink,X-612*S,Y-340*S,1224*S,680*S);
    Label(TEXT("V E S P E R A     /     W A T C H   R E G I S T E R"),X,Y-313*S,1.55f*S,Amber,true);
    Label(TEXT("NORTH"),X,Y-252*S,S,Paper,true);
    const int32 Mask=GS->Gears[0];
    const Frost::Campaign::District* Nearest=nullptr;
    double Best=1.e12;
    for (const auto& Site:Frost::Campaign::Sites)
    {
        const float A=X+Site.east*9.55f*S, B=Y-Site.north*5.1f*S;
        const FLinearColor Shade=(Site.bit&Mask)?Jade:Paper;
        DrawRect(Shade,A-4*S,B-4*S,8*S,8*S);
        Label(UTF8_TO_TCHAR(Site.name),A,B+10*S,1.04f*S,Shade,true);
        const double Range=FVector::Dist2D(Me->GetActorLocation(),FVector(100*Site.north,100*Site.east,0));
        if (Range<Best) {Best=Range; Nearest=&Site;}
    }
    for (const auto& P:FrostLayout::All)
    {
        if (P.Id>7 && (P.Id<51 || P.Id>56)) continue;
        const float A=X+float(P.X)*9.55f*S, B=Y-float(P.Y)*5.1f*S;
        DrawRect(Amber,A-1.5f*S,B-1.5f*S,3*S,3*S);
        if (P.Id<=7) Label(UTF8_TO_TCHAR(P.Title),A,B+5*S,.77f*S,Amber,true);
    }
    for (TActorIterator<AFrostWarden> It(GetWorld());It;++It)
    {
        const FVector Pos=It->GetActorLocation();
        const float A=X+float(Pos.Y)*.0955f*S, B=Y-float(Pos.X)*.051f*S;
        const float Rad=float(It->GetActorRotation().Yaw)*PI/180.f;
        DrawRect(Tint(It->Slot),A-6*S,B-6*S,12*S,12*S);
        DrawLine(A,B,A+FMath::Sin(Rad)*20*S,B-FMath::Cos(Rad)*20*S,Paper,2*S);
    }
    if (Nearest)
    {
        const FString Body=UTF8_TO_TCHAR((Nearest->bit&Mask)?Nearest->evidence:Nearest->mission);
        Label(Body,X,Y+247*S,.87f*S,Paper,true);
    }
    Label(TEXT("Jade marks completed sites.   /   M to close"),X,Y+296*S,S,Jade,true);
}

void AFrostHUD::DrawHUD()
{
    Super::DrawHUD();
    APlayerController* PC=GetOwningPlayerController();
    if (!Canvas || !PC) return;
    const float W=float(Canvas->SizeX),H=float(Canvas->SizeY),S=FMath::Min(W/1280,H/720);
    if (GetNetMode()==NM_Standalone) { Lobby(PC,W,H); return; }
    AFrostWarden* Me=Cast<AFrostWarden>(PC->GetPawn());
    AFrostState* GS=GetWorld()->GetGameState<AFrostState>();
    if (!Me || !GS || Me->Slot<0 || GS->Gears.Num()!=Frost::Size) return;
    if (PC->WasInputKeyJustPressed(EKeys::Escape))
    {
        if (Me->bChart) Me->bChart=false;
        else UGameplayStatics::OpenLevel(this,FName(TEXT("/Engine/Maps/Entry")),true);
        return;
    }
    if (Me->bChart) { Chart(Me,GS,W,H); return; }
    const int32* G=GS->Gears.GetData();
    DrawRect(Ink,20*S,20*S,349*S,74*S);
    Label(FString::Printf(TEXT("%s    /    %d of 12    /    M   Map"),*CoatName(Me->Slot),Frost::Campaign::count(G[0])),35*S,30*S,1.19f*S,Tint(Me->Slot));
    Label(GS->Online==2?TEXT("WASD   Move     E / Q   Operate     Esc   Leave"):TEXT("Waiting for a partner   /   UDP 7777"),35*S,64*S,.89f*S,Paper);
    if (GS->bSaveFailed)
        Label(TEXT("Checkpoint unavailable. Check disk access."),35*S,107*S,S,Amber);
    static const TCHAR* Points[]={TEXT("N"),TEXT("NE"),TEXT("E"),TEXT("SE"),TEXT("S"),TEXT("SW"),TEXT("W"),TEXT("NW")};
    Label(Points[(FMath::RoundToInt(PC->GetControlRotation().Yaw/45.)+8)&7],W*.5f,28*S,1.39f*S,Paper,true);
    const int32 Id=Me->Aim();
    DrawRect(Id>0?Amber:Paper,W*.5f-2*S,H*.5f-2*S,4*S,4*S);
    const bool End=G[1]>=150;
    FString Title,Body;
    if (Id>0)
    {
        for (const auto& P:FrostLayout::All) if (P.Id==Id) Title=UTF8_TO_TCHAR(P.Title);
        Body=UTF8_TO_TCHAR(Frost::Campaign::card(G,Me->Slot,Id));
    }
    else if (End)
    {
        Title=TEXT("Twenty-seven voices   /   Vespera");
        Body=UTF8_TO_TCHAR(Frost::Campaign::card(G,Me->Slot,-2));
    }
    else
    {
        Title=TEXT("The crossing");
        Body=UTF8_TO_TCHAR(Frost::Campaign::card(G,Me->Slot,-3));
        if (Body.IsEmpty() && Me->GetActorLocation().X < -3600)
            Body=TEXT("Find Steward Mara on the left, just ahead.\nM   Open the register and town map.");
    }
    if (!Body.IsEmpty()) Panel(Title,Body,W,H-22*S);
    if (Me->NoteTime>0 && !Me->Note.IsEmpty()) Panel(TEXT("Watch report"),Me->Note,W,205*S);
}
