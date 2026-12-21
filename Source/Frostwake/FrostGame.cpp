#include "FrostGame.h"
#include "FrostLayout.h"
#include "FrostCheckpoint.h"
#include "EngineUtils.h"
#include "Engine/Font.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/Crc.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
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
    FVector StartPoint(int32 Index) { return FVector(-11000,Index ? 100 : -100,100); }
    const FLinearColor Paper(.91f,.9f,.80f);
    const FLinearColor Amber(1.f,.63f,.24f);
    const FLinearColor Jade(.37f,.94f,.86f);
    const FLinearColor Ink(.009f,.022f,.038f,.94f);
    const FLinearColor Faded(.48f,.52f,.50f);
    const FLinearColor Engraved(.25f,.19f,.11f,.96f);
    const FLinearColor Slate(.028f,.055f,.068f,.98f);
    struct FPassage
    {
        int32 Bit;
        float East;
        float North;
        const TCHAR* Name;
    };
    constexpr FPassage PassageList[] = {
        {1,0,-58,TEXT("Southgate")},
        {2,-65,0,TEXT("West Canal")},
        {4,65,0,TEXT("East Canal")},
        {8,-32,12,TEXT("High Ward")},
        {8,0,19,TEXT("High Ward")},
        {8,32,12,TEXT("High Ward")},
        {16,0,31,TEXT("The Crossing")}
    };
    FString GateHint(int32 Bit)
    {
        return FString(UTF8_TO_TCHAR(Frost::Campaign::closed(Bit)));
    }
    FString ChapterTitle(int32 Chapter)
    {
        const FString Name=UTF8_TO_TCHAR(Frost::Campaign::chapterName(Chapter));
        return Chapter<=5 ? FString::Printf(TEXT("%02d   /   %s"),Chapter,*Name) : Name;
    }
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
    if (Fortress) Fortress->ApplyState(Gears.GetData());
    if (GetWorld()->GetTimeSeconds() < RetryAt) return;
    bSaveFailed=!WriteWatch(Gears.GetData(),WatchSeed);
    if (bSaveFailed)
    {
        RetryAt=GetWorld()->GetTimeSeconds()+5.;
        return;
    }
    LastMask=Gears[0];
    LastCars=Gears[6];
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
    // Partners can stand at opposite ends of the 230 m wide map.
    bAlwaysRelevant = true;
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
    if (HasAuthority() && (GetActorLocation().Z < -50 || GetActorLocation().X>5900 || GetActorLocation().X < -12300 || FMath::Abs(GetActorLocation().Y)>11600))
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

namespace
{
    // The server always sends canonical text. Translate only on the local HUD,
    // before wrapping. Replacement text never enters the matcher a second time.
    struct FGermanHudText
    {
        TMap<FString,FString> Lexicon;
        TMap<TCHAR,TArray<FString>> ByInitial;

        FGermanHudText()
        {
            const TCHAR* Files[] = { TEXT("de-games.json"), TEXT("de-rules.json"),
                TEXT("de-story.json"), TEXT("de-ui.json"), TEXT("de-native.json") };
            for (const TCHAR* File : Files)
            {
                const FString Path=FPaths::Combine(FPaths::ProjectContentDir(),TEXT("Data"),File);
                FString Json;
                TSharedPtr<FJsonObject> Object;
                if (!FFileHelper::LoadFileToString(Json,*Path) ||
                    !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Object) ||
                    !Object.IsValid()) continue;
                for (const auto& Entry : Object->Values)
                {
                    FString Translation;
                    if (!Entry.Key.IsEmpty() && Entry.Value.IsValid() && Entry.Value->TryGetString(Translation))
                        Lexicon.Add(Entry.Key,Translation);
                }
            }
            for (const auto& Entry : Lexicon)
                ByInitial.FindOrAdd(Entry.Key[0]).Add(Entry.Key);
            for (auto& Group : ByInitial)
                Group.Value.Sort([](const FString& A,const FString& B) { return A.Len()>B.Len(); });
        }

        FString Translate(const FString& Source) const
        {
            if (const FString* Exact=Lexicon.Find(Source)) return *Exact;
            FString Out;
            Out.Reserve(Source.Len());
            for (int32 Pos=0;Pos<Source.Len();)
            {
                const int32 Begin=Pos;
                if (const TArray<FString>* Keys=ByInitial.Find(Source[Pos]))
                {
                    for (const FString& Key : *Keys)
                    {
                        const int32 End=Pos+Key.Len();
                        if (End>Source.Len() || FCString::Strncmp(*Source+Pos,*Key,Key.Len())!=0) continue;
                        if (Pos>0 && FChar::IsAlpha(Source[Pos-1]) && FChar::IsAlpha(Source[Pos])) continue;
                        if (End<Source.Len() && FChar::IsAlpha(Source[End-1]) && FChar::IsAlpha(Source[End])) continue;
                        Out+=Lexicon.FindChecked(Key);
                        Pos=End;
                        break;
                    }
                }
                if (Pos==Begin) Out.AppendChar(Source[Pos++]);
            }
            return Out;
        }
    };
}

FString AFrostHUD::Localize(const FString& Source) const
{
    if (!bGerman || Source.IsEmpty()) return Source;
    static const FGermanHudText German;
    if (const FString* Cached=Translations.Find(Source)) return *Cached;
    if (Translations.Num()>=1024) Translations.Reset();
    return Translations.Add(Source,German.Translate(Source));
}

void AFrostHUD::Label(const FString& Text, float X, float Y, float Scale, FLinearColor Color, bool Center)
{
    LabelRaw(Localize(Text),X,Y,Scale,Color,Center);
}

void AFrostHUD::LabelRaw(const FString& Text,float X,float Y,float Scale,FLinearColor Color,bool Center,float MaxWidth)
{
    UFont* Font=GEngine->GetMediumFont();
    if (Center || MaxWidth>0.f)
    {
        float Width=0,Height=0;
        GetTextSize(Text,Width,Height,Font,Scale);
        if (MaxWidth>0.f && Width>MaxWidth)
        {
            Scale*=MaxWidth/Width;
            Width=MaxWidth;
        }
        if (Center) X-=Width*.5f;
    }
    DrawText(Text,FLinearColor(0,0,0,.75f),X+1,Y+1,Font,Scale);
    DrawText(Text,Color,X,Y,Font,Scale);
}

void AFrostHUD::Paragraph(const FString& Text,float X,float Y,float Width,float Scale,FLinearColor Color)
{
    TArray<FString> Words;
    Localize(Text).ParseIntoArrayWS(Words);
    FString Line;
    for (const FString& Word : Words)
    {
        const FString Next=Line.IsEmpty() ? Word : Line+TEXT(" ")+Word;
        float Measured=0.f, TextHeight=0.f;
        GetTextSize(Next,Measured,TextHeight,GEngine->GetMediumFont(),Scale);
        if (Measured>Width && !Line.IsEmpty())
        {
            LabelRaw(Line,X,Y,Scale,Color,false,Width);
            Line=Word;
            Y+=24.f*Scale;
        }
        else Line=Next;
    }
    if (!Line.IsEmpty()) LabelRaw(Line,X,Y,Scale,Color,false,Width);
}

void AFrostHUD::Diamond(float X,float Y,float Size,FLinearColor Color)
{
    const float Weight=FMath::Max(1.f,Size*.21f);
    DrawLine(X-Size,Y,X,Y-Size,Color,Weight);
    DrawLine(X,Y-Size,X+Size,Y,Color,Weight);
    DrawLine(X+Size,Y,X,Y+Size,Color,Weight);
    DrawLine(X,Y+Size,X-Size,Y,Color,Weight);
}

void AFrostHUD::Panel(const FString& Title,const FString& Text,float ScreenWidth,float Bottom)
{
    const float S=FMath::Clamp(FMath::Min(Canvas->SizeY/840.f,ScreenWidth/1340.f),.55f,2.6f);
    TArray<FString> Lines;
    Localize(Text).ParseIntoArrayLines(Lines,false);
    const float Height=(67.f+Lines.Num()*24.f)*S;
    const float X=ScreenWidth*.5f, Y=Bottom-Height;
    DrawRect(Ink,X-346*S,Y,692*S,Height);
    DrawRect(Amber,X-346*S,Y,692*S,2*S);
    LabelRaw(Localize(Title),X,Y+12*S,1.43f*S,Amber,true,655*S);
    for (int32 k=0;k<Lines.Num();k++)
        LabelRaw(Lines[k],X,Y+(45+24*k)*S,1.1f*S,Paper,true,655*S);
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
    const float S=FMath::Min(W/1440.f,H/900.f);
    const float Left=(W-1440.f*S)*.5f, Top=(H-900.f*S)*.5f;
    const auto X=[=](float East){return Left+(480.f+East*3.78f)*S;};
    const auto Y=[=](float North){return Top+(326.f-North*3.78f)*S;};
    const int32* G=GS->Gears.GetData();
    const int32 Chapter=Frost::Campaign::chapter(G);
    const int32 Count=int32(UE_ARRAY_COUNT(Frost::Campaign::Sites));
    APlayerController* PC=GetOwningPlayerController();

    if (Selection<0)
    {
        double Best=1.e12;
        for (int32 I=0;I<Count;++I)
        {
            const auto& Site=Frost::Campaign::Sites[I];
            const double Range=FVector::Dist2D(Me->GetActorLocation(),FVector(100*Site.north,100*Site.east,0));
            if (Range<Best) { Best=Range; Selection=I; }
        }
    }
    if (PC->WasInputKeyJustPressed(EKeys::Left) || PC->WasInputKeyJustPressed(EKeys::Q))
        Selection=(Selection+Count-1)%Count;
    if (PC->WasInputKeyJustPressed(EKeys::Right) || PC->WasInputKeyJustPressed(EKeys::E))
        Selection=(Selection+1)%Count;
    if (PC->WasInputKeyJustPressed(EKeys::Enter))
        Tracking=Tracking==Selection ? -1 : Selection;

    DrawRect(Ink,0,0,W,H);
    DrawRect(Slate,Left+24*S,Top+24*S,912*S,852*S);
    DrawRect(Slate,Left+944*S,Top+24*S,472*S,852*S);
    Label(TEXT("V E S P E R A     /     T O W N   C H A R T"),Left+54*S,Top+45*S,1.18f*S,Amber);
    Label(TEXT("NORTH"),X(0),Top+50*S,S,Paper,true);
    DrawLine(X(0),Top+75*S,X(0),Top+95*S,Amber,2*S);
    Diamond(X(0),Top+75*S,4*S,Amber);
    const auto District=[&](float West,float North,float East,float South,bool bOpen)
    {
        DrawRect(bOpen ? FLinearColor(.076f,.116f,.12f) : FLinearColor(.024f,.041f,.05f),
            X(West),Y(North),X(East)-X(West),Y(South)-Y(North));
        DrawLine(X(West),Y(North),X(East),Y(North),Engraved,2*S);
        DrawLine(X(West),Y(South),X(East),Y(South),Engraved,2*S);
        DrawLine(X(West),Y(North),X(West),Y(South),Engraved,2*S);
        DrawLine(X(East),Y(North),X(East),Y(South),Engraved,2*S);
    };
    District(-65,-58,65,-122,true);
    District(-65,12,65,-58,(G[216]&1)!=0);
    District(-115,32,-65,-32,(G[216]&2)!=0);
    District(65,32,115,-32,(G[216]&4)!=0);
    District(-65,58,65,12,(G[216]&8)!=0);
    District(-16,19,16,12,(G[216]&1)!=0);
    District(-11,58,11,31,(G[216]&16)!=0);

    for (const FPassage& Gate : PassageList)
    {
        const float A=X(Gate.East), B=Y(Gate.North);
        const bool bOpen=(G[216]&Gate.Bit)!=0;
        const bool bSide=Gate.Bit==2 || Gate.Bit==4;
        DrawRect(bOpen ? Jade : Amber,A-(bSide?2.f:10.f)*S,B-(bSide?10.f:2.f)*S,
            (bSide?4.f:20.f)*S,(bSide?20.f:4.f)*S);
        if (!bOpen) Diamond(A,B,6*S,Amber);
    }

    for (const auto& P:FrostLayout::All)
    {
        if (P.Id>7 && (P.Id<51 || P.Id>56)) continue;
        const float A=X(float(P.X)), B=Y(float(P.Y));
        const float Radius=P.Id<=7 ? 3.f*S : 1.7f*S;
        DrawRect(P.Id<=7 ? Paper : Faded,A-Radius,B-Radius,2*Radius,2*Radius);
    }
    for (int32 I=0;I<Count;++I)
    {
        const auto& Site=Frost::Campaign::Sites[I];
        const float A=X(float(Site.east)), B=Y(float(Site.north));
        const int32 Key=Frost::Campaign::required(Site.bit);
        const bool bLocked=Key && !(Key&G[216]);
        const FLinearColor Color=(Site.bit&G[0]) ? Jade : bLocked ? Faded : Paper;
        const float Offset=Site.bit==32 || Site.bit==256 || Site.bit==512 ? -28.f : 10.f;
        Diamond(A,B,5.6f*S,Color);
        if (Selection==I) Diamond(A,B,10.f*S,Amber);
        if (Tracking==I) DrawRect(Amber,A-2.4f*S,B-2.4f*S,4.8f*S,4.8f*S);
        Label(UTF8_TO_TCHAR(Site.name),A,B+Offset*S,.92f*S,Selection==I ? Amber : Color,true);
    }
    for (TActorIterator<AFrostWarden> It(GetWorld());It;++It)
    {
        if (It->Slot<0) continue;
        const FVector Pos=It->GetActorLocation();
        const float A=X(float(Pos.Y*.01)), B=Y(float(Pos.X*.01));
        const float Rad=float(It->GetActorRotation().Yaw)*PI/180.f;
        DrawRect(Ink,A-7*S,B-7*S,14*S,14*S);
        DrawRect(Tint(It->Slot),A-5*S,B-5*S,10*S,10*S);
        DrawLine(A,B,A+FMath::Sin(Rad)*17*S,B-FMath::Cos(Rad)*17*S,Paper,2*S);
    }

    const float Side=Left+976*S;
    Label(TEXT("W A T C H   R E G I S T E R"),Side,Top+54*S,1.10f*S,Amber);
    LabelRaw(Localize(ChapterTitle(Chapter)),Side,Top+102*S,1.74f*S,Paper,false,406*S);
    Paragraph(UTF8_TO_TCHAR(Frost::Campaign::story(Chapter)),Side,Top+159*S,400*S,1.05f*S,Paper);
    DrawLine(Side,Top+363*S,Side+400*S,Top+363*S,Engraved,2*S);
    const auto& Focus=Frost::Campaign::Sites[Selection];
    const int32 Need=Frost::Campaign::required(Focus.bit);
    const bool bLocked=Need && !(Need&G[216]);
    const bool bDone=(Focus.bit&G[0])!=0;
    Label(bDone ? TEXT("E V I D E N C E") : bLocked ? TEXT("G A T E   C L O S E D") : TEXT("O B J E C T I V E"),
        Side,Top+391*S,.98f*S,bDone ? Jade : Amber);
    Label(UTF8_TO_TCHAR(Focus.name),Side,Top+428*S,1.52f*S,Paper);
    const FString Description=bLocked ? GateHint(Need) : FString(UTF8_TO_TCHAR(bDone ? Focus.evidence : Focus.mission));
    Paragraph(Description,Side,Top+474*S,400*S,1.03f*S,Paper);
    Label(TEXT("Q / E   Browse sites"),Side,Top+706*S,S,Paper);
    Label(Tracking==Selection ? TEXT("Enter   Clear waypoint") : TEXT("Enter   Set waypoint"),Side,Top+746*S,S,Amber);
    Label(TEXT("M   Close chart"),Side,Top+787*S,S,Paper);
    Label(TEXT("Jade   Restored sites and open gates"),Left+54*S,Top+833*S,.95f*S,Jade);
    Label(TEXT("Gold   Closed gates and selection"),Left+520*S,Top+833*S,.95f*S,Amber);
}

void AFrostHUD::DrawHUD()
{
    Super::DrawHUD();
    APlayerController* PC=GetOwningPlayerController();
    if (!Canvas || !PC) return;
    const float W=float(Canvas->SizeX),H=float(Canvas->SizeY),S=FMath::Min(W/1280,H/720);
    if (!bReadLanguage)
    {
        bReadLanguage=true;
        GConfig->GetBool(TEXT("Frostwake.HUD"),TEXT("German"),bGerman,GGameUserSettingsIni);
    }
    if (PC->WasInputKeyJustPressed(EKeys::F8))
    {
        bGerman=!bGerman;
        GConfig->SetBool(TEXT("Frostwake.HUD"),TEXT("German"),bGerman,GGameUserSettingsIni);
        GConfig->Flush(false,GGameUserSettingsIni);
    }
    const auto Language=[&]()
    {
        LabelRaw(bGerman ? TEXT("[ F8 ]  English") : TEXT("[ F8 ]  Deutsch"),W-80*S,H-33*S,.95f*S,Paper,true);
    };
    if (GetNetMode()==NM_Standalone) { Lobby(PC,W,H); Language(); return; }
    AFrostWarden* Me=Cast<AFrostWarden>(PC->GetPawn());
    AFrostState* GS=GetWorld()->GetGameState<AFrostState>();
    if (!Me || !GS || Me->Slot<0 || GS->Gears.Num()!=Frost::Size) return;
    if (PC->WasInputKeyJustPressed(EKeys::Escape))
    {
        if (Me->bChart) Me->bChart=false;
        else UGameplayStatics::OpenLevel(this,FName(TEXT("/Engine/Maps/Entry")),true);
        return;
    }
    if (Me->bChart) { Chart(Me,GS,W,H); Language(); return; }
    Language();
    Selection=-1;
    const int32* G=GS->Gears.GetData();
    const int32 Chapter=Frost::Campaign::chapter(G);
    const double Now=GetWorld()->GetTimeSeconds();
    if (Chapter!=LastChapter)
    {
        LastChapter=Chapter;
        BriefUntil=Now+10.;
    }
    DrawRect(Ink,20*S,20*S,372*S,86*S);
    DrawRect(Tint(Me->Slot),20*S,20*S,3*S,86*S);
    LabelRaw(Localize(ChapterTitle(Chapter)),36*S,29*S,1.24f*S,Amber,false,345*S);
    Label(FString::Printf(TEXT("%s   /   %d of 12   /   M   Chart"),*CoatName(Me->Slot),Frost::Campaign::count(G[0])),
        36*S,55*S,.96f*S,Tint(Me->Slot));
    LabelRaw(Localize(GS->Online==2 ? TEXT("WASD   Move     E / Q   Operate     Esc   Leave")
        : TEXT("Waiting for a partner   /   UDP 7777")),36*S,80*S,.87f*S,Paper,false,345*S);
    if (GS->bSaveFailed) Label(TEXT("Checkpoint unavailable. Check disk access."),35*S,114*S,S,Amber);

    static const TCHAR* Points[]={TEXT("N"),TEXT("NE"),TEXT("E"),TEXT("SE"),TEXT("S"),TEXT("SW"),TEXT("W"),TEXT("NW")};
    static const TCHAR* GermanPoints[]={TEXT("N"),TEXT("NO"),TEXT("O"),TEXT("SO"),TEXT("S"),TEXT("SW"),TEXT("W"),TEXT("NW")};
    const TCHAR* const* Directions=bGerman ? GermanPoints : Points;
    const double Yaw=PC->GetControlRotation().Yaw;
    LabelRaw(Directions[(FMath::RoundToInt(Yaw/45.)+8)&7],W*.5f,28*S,1.39f*S,Paper,true);
    if (Tracking>=0)
    {
        const auto& Site=Frost::Campaign::Sites[Tracking];
        const FVector D=FVector(Site.north,Site.east,0)*100.-Me->GetActorLocation();
        const double Bearing=FMath::RadiansToDegrees(FMath::Atan2(D.Y,D.X));
        const TCHAR* Heading=Directions[(FMath::RoundToInt(Bearing/45.)+8)&7];
        const FString Waypoint=FString::Printf(TEXT("%s   %s   %d m"),*Localize(UTF8_TO_TCHAR(Site.name)),Heading,int32(D.Size2D()*.01));
        LabelRaw(Waypoint,W*.5f,62*S,S,Amber,true);
    }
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
        Title=TEXT("The Last Crossing");
        Body=UTF8_TO_TCHAR(Frost::Campaign::card(G,Me->Slot,-2));
    }
    else
    {
        Title=TEXT("The crossing");
        Body=UTF8_TO_TCHAR(Frost::Campaign::card(G,Me->Slot,-3));
        if (Body.IsEmpty())
        {
            const FVector Look=PC->GetControlRotation().Vector().GetSafeNormal2D();
            for (const FPassage& Gate : PassageList)
            {
                const FVector D=FVector(Gate.North,Gate.East,0)*100.-Me->GetActorLocation();
                if (D.Size2D()>710. || FVector::DotProduct(D.GetSafeNormal2D(),Look)<.30) continue;
                const bool bOpen=(G[216]&Gate.Bit)!=0;
                Title=FString(Gate.Name)+(bOpen ? TEXT("   /   Open") : TEXT("   /   Closed"));
                Body=bOpen ? TEXT("The way is clear. Both wardens may pass.") : GateHint(Gate.Bit);
                break;
            }
        }
        if (Body.IsEmpty() && Me->GetActorLocation().X < -10600)
            Body=TEXT("Find Steward Mara on the left, just ahead.\nM   Open the register and town map.");
    }
    if (!Body.IsEmpty()) Panel(Title,Body,W,H-22*S);
    if (Me->NoteTime>0 && !Me->Note.IsEmpty()) Panel(TEXT("Watch report"),Me->Note,W,218*S);
    else if (Now<BriefUntil && Id<0 && !End)
    {
        const float X=W-414*S;
        DrawRect(Ink,X,20*S,394*S,213*S);
        Label(ChapterTitle(Chapter),X+16*S,35*S,1.16f*S,Amber);
        Paragraph(UTF8_TO_TCHAR(Frost::Campaign::story(Chapter)),X+16*S,75*S,362*S,.92f*S,Paper);
    }
}
