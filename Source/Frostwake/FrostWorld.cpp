#include "FrostWorld.h"
#include "FrostRules.h"
#include "FrostMeshLibrary.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/BoxComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/GameStateBase.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace FrostScenery
{
enum class EFinish : uint8 { Standard, CarvedStone, Fabric, Roof, Human, Metal, Wood, Brick, Stucco, Paving, Leaf, Petal };

static EFinish FinishFor(const FString& Kind)
{
    if (Kind.StartsWith(TEXT("m:human"))) return EFinish::Human;
    if (Kind.StartsWith(TEXT("m:cloth"))) return EFinish::Fabric;
    if (Kind.StartsWith(TEXT("m:leaf"))) return EFinish::Leaf;
    if (Kind.StartsWith(TEXT("m:petal"))) return EFinish::Petal;
    if (Kind.StartsWith(TEXT("m:stone"))) return EFinish::CarvedStone;
    if (Kind.StartsWith(TEXT("m:roof"))) return EFinish::Roof;
    if (Kind.StartsWith(TEXT("m:metal"))) return EFinish::Metal;
    if (Kind.StartsWith(TEXT("m:timber"))) return EFinish::Wood;
    if (Kind.StartsWith(TEXT("m:brick"))) return EFinish::Brick;
    if (Kind.StartsWith(TEXT("m:stucco")) || Kind.StartsWith(TEXT("m:plaster"))) return EFinish::Stucco;
    if (Kind.StartsWith(TEXT("m:paving"))) return EFinish::Paving;
    return EFinish::Standard;
}

struct FPart
{
    int32 Shape;
    EFinish Finish;
    FVector Center;
    FVector Size;
    FQuat Rotation;
    FColor Color;
    bool bSolid;
    float Glow;
    FString Tag;
};

// The source is right-handed, in meters, with +Y north. Exchanging X/Y maps
// north to UE forward and changes the sign of every axis-angle rotation.
static TArray<FPart> ReadParts()
{
    FString Json;
    const FString File = FPaths::ProjectContentDir() / TEXT("Data/World.json");
    TArray<TSharedPtr<FJsonValue>> Rows;
    if (!FFileHelper::LoadFileToString(Json, *File)
        || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Rows) || Rows.IsEmpty())
    {
        UE_LOG(LogTemp, Fatal, TEXT("Frostwake requires the generated scene at %s"), *File);
    }

    TArray<FPart> Parts;
    Parts.Reserve(Rows.Num());
    for (const auto& Row : Rows)
    {
        const auto& V = Row->AsArray();
        if (V.Num() != 14)
        {
            UE_LOG(LogTemp, Fatal, TEXT("Bad Frostwake scene record %d"), Parts.Num());
        }
        const FString Kind = V[0]->AsString();
        const int32 Shape = FindShape(Kind);
        if (Shape == INDEX_NONE)
        {
            UE_LOG(LogTemp, Error, TEXT("Unknown Vespera geometry %s"), *Kind);
            continue;
        }
        FPart& P = Parts.AddDefaulted_GetRef();
        P.Shape = Shape;
        P.Finish = P.Shape >= FirstCustom ? FinishFor(Kind) : EFinish::Standard;
        P.Center = FVector(V[2]->AsNumber(), V[1]->AsNumber(), V[3]->AsNumber()) * 100.;
        // A custom mesh has an authored local origin and dimensionless
        // instance scales. Primitive sizes are full extents in metres.
        P.Size = FVector(V[5]->AsNumber(), V[4]->AsNumber(), V[6]->AsNumber());
        if (P.Shape < FirstCustom)
        {
            P.Size *= 100.;
            const double Long = P.Size.GetMax(), Short = P.Size.GetMin();
            if (Long <= 500. && Short >= 4. && Long <= Short * 12.)
            {
                if (P.Shape == Box) P.Shape = DressedBlock;
                if (P.Shape == Cylinder) P.Shape = TurnedCylinder;
            }
        }
        P.Color = FColor::FromHex(V[7]->AsString());
        P.Rotation = FQuat(FVector::UpVector, -FMath::DegreesToRadians(V[8]->AsNumber()))
            * FQuat(FVector::ForwardVector, -FMath::DegreesToRadians(V[9]->AsNumber()))
            * FQuat(FVector::RightVector, -FMath::DegreesToRadians(V[10]->AsNumber()));
        P.bSolid = V[11]->AsBool();
        P.Glow = static_cast<float>(V[12]->AsNumber());
        P.Tag = V[13]->AsString();
    }
    return Parts;
}

static const TArray<FPart>& Parts()
{
    // Plain values only, never shared UObjects between different PIE worlds.
    static const TArray<FPart> Data = ReadParts();
    return Data;
}

template <typename T>
static T* Attach(AActor* Host, USceneComponent* Parent, bool bStatic = false)
{
    T* Component = NewObject<T>(Host);
    Component->SetMobility(bStatic ? EComponentMobility::Static : EComponentMobility::Movable);
    Component->SetupAttachment(Parent);
    return Component;
}

// Local to one build. Once registered, the components hold their mesh and
// material references. Each material is shared across all matching batches.
struct FPalette
{
    UStaticMesh* Meshes[4];
    TMap<int32, UStaticMesh*> Generated;
    UMaterialInterface* Material;
    bool bCustom;
    TMap<uint64, UMaterialInstanceDynamic*> Colors;

    FPalette()
    {
        Meshes[Box] = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
        Meshes[Cylinder] = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
        Meshes[Cone] = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone"));
        Meshes[Sphere] = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
        for (const UStaticMesh* Mesh : Meshes)
        {
            if (!Mesh)
            {
                UE_LOG(LogTemp, Fatal, TEXT("Frostwake requires /Engine/BasicShapes in the cook"));
            }
        }
        Material = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Frostwake/M_Frostwake.M_Frostwake"),
            nullptr, LOAD_Quiet | LOAD_NoWarn);
        bCustom = Material != nullptr;
        if (!Material)
        {
            Material = Meshes[Box]->GetMaterial(0);
            UE_LOG(LogTemp, Warning, TEXT("Using BasicShapes material. Run Tools/materials.py in UE for glow and grain."));
        }
    }

    UStaticMesh* Resolve(int32 Shape)
    {
        if (Shape >= Box && Shape < Light) return Meshes[Shape];
        if (auto* Found = Generated.Find(Shape)) return *Found;
        UStaticMesh* Result = BuildShape(Shape,Material);
        Generated.Add(Shape,Result);
        return Result;
    }

    static uint64 Swatch(FColor Color, float Glow, bool bStatic, EFinish Finish = EFinish::Standard)
    {
        return uint64(Color.R) << 16 | uint64(Color.G) << 8 | uint64(Color.B)
            | uint64(FMath::Clamp(FMath::RoundToInt(Glow * 32.f), 0, 255)) << 24
            | uint64(bStatic) << 32 | uint64(Finish) << 33;
    }

    // Match the shared architectural palette. Small props and moving parts
    // keep their solid colours so a moving mechanism never slides under a map.
    static void AddTexture(UMaterialInstanceDynamic* MID, uint32 RGB, EFinish Finish)
    {
        const TCHAR* Tile = nullptr;
        float Scale = 0.f;
        float Gain = 0.f;
        switch (Finish)
        {
            case EFinish::CarvedStone: RGB = 0xdab577; break;
            case EFinish::Roof: RGB = 0xba5535; break;
            case EFinish::Wood: RGB = 0x845342; break;
            case EFinish::Stucco: RGB = 0xdab577; break;
            case EFinish::Brick: RGB = 0xa68c74; break;
            case EFinish::Paving: RGB = 0xbeaa92; break;
            case EFinish::Leaf: RGB = 0x80904c; break;
            case EFinish::Standard: break;
            default: return;
        }
        switch (RGB)
        {
            case 0x564842: case 0xa68c74: case 0xc1a887: case 0xe8d5b1:
            case 0x38415a: case 0x5c6980: case 0x8492a7:
                Tile = TEXT("brick"); Scale = 340.f; Gain = 4.8f; break;
            case 0xba5535: case 0x99402b:
                Tile = TEXT("roof"); Scale = 290.f; Gain = 9.f; break;
            case 0xdab577: case 0xbb6947: case 0xdc996f: case 0xead9b7: case 0xc36857: case 0x90a18b:
                Tile = TEXT("stucco"); Scale = 250.f; Gain = 1.5f; break;
            case 0xbeaa92: case 0xa08d7a:
                Tile = TEXT("paving"); Scale = 295.f; Gain = 9.5f; break;
            case 0x254536: case 0x80904c: case 0x507542: case 0x98a15b:
                Tile = TEXT("grass"); Scale = 310.f; Gain = 8.f; break;
            case 0x553935: case 0x845342: case 0xbc885c:
                Tile = TEXT("timber"); Scale = 170.f; Gain = 6.4f; break;
            default: return;
        }
        if (Finish == EFinish::Leaf) { Scale = 135.f; Gain = 5.2f; }
        if (Finish == EFinish::CarvedStone) { Scale = 160.f; Gain = 1.4f; }
        const FString Path = FString::Printf(TEXT("/Game/Frostwake/Art/%s.%s"), Tile, Tile);
        if (UTexture2D* Map = LoadObject<UTexture2D>(nullptr, *Path))
        {
            MID->SetTextureParameterValue(TEXT("DetailMap"), Map);
            MID->SetScalarParameterValue(TEXT("DetailGain"), Gain);
            MID->SetScalarParameterValue(TEXT("RepeatCm"), Scale);
        }
    }

    UMaterialInstanceDynamic* Surface(AActor* Host, uint64 Key)
    {
        if (auto* Found = Colors.Find(Key))
        {
            return *Found;
        }
        const FColor RGB(uint8((Key >> 16) & 255), uint8((Key >> 8) & 255), uint8(Key & 255));
        const float Glow = float((Key >> 24) & 255) / 32.f;
        const bool bStatic = (Key & (uint64(1) << 32)) != 0;
        UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Material, Host);
        FLinearColor Color = FLinearColor::FromSRGBColor(RGB);
        if (!bCustom)
        {
            Color *= 1.f + Glow;
            Color.A = 1.f;
        }
        MID->SetVectorParameterValue(TEXT("Color"), Color);
        if (bCustom)
        {
            const EFinish Finish = static_cast<EFinish>((Key >> 33) & 127);
            const bool bFabric = Finish == EFinish::Human || Finish == EFinish::Fabric || Finish == EFinish::Petal;
            const uint32 Hue = uint32(Key & 0xffffff);
            const bool bWater = Hue == 0x4fadaa;
            const bool bDetailed = bStatic && !bFabric && !bWater && Glow == 0.f;
            const bool bMetal = Finish == EFinish::Metal ||
                (!bFabric && (Hue == 0xaa622c || Hue == 0xffbb48 || Hue == 0xdfad62 || Hue == 0x95633c));
            if (bDetailed) AddTexture(MID, Hue, Finish);
            MID->SetScalarParameterValue(TEXT("Ripple"), bWater ? 1.f : 0.f);
            MID->SetScalarParameterValue(TEXT("Glow"), Glow * 2.2f);
            MID->SetScalarParameterValue(TEXT("Grain"), bDetailed ? 1.f : 0.f);
            MID->SetScalarParameterValue(TEXT("Metal"), bMetal ? 0.52f : 0.f);
            MID->SetScalarParameterValue(TEXT("Roughness"), bWater ? .13f : bMetal ? .32f : bFabric ? .81f : bStatic ? .75f : .52f);
        }
        Colors.Add(Key, MID);
        return MID;
    }
};

static UInstancedStaticMeshComponent* MeshBatch(AActor* Host, USceneComponent* Parent,
    UStaticMesh* Mesh, UMaterialInterface* Surface, bool bStatic, bool bAvatar)
{
    auto* Batch = Attach<UInstancedStaticMeshComponent>(Host, Parent, bStatic);
    Batch->SetCanEverAffectNavigation(false);
    Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Batch->SetGenerateOverlapEvents(false);
    Batch->SetStaticMesh(Mesh);
    Batch->SetMaterial(0, Surface);
    Batch->SetOwnerNoSee(bAvatar);
    return Batch;
}

static void AddGeometry(AActor* Host, USceneComponent* Parent, FPalette& Palette,
    const TArray<const FPart*>& Group, bool bStatic, bool bAvatar, const FVector& Pivot)
{
    TMap<uint64, TArray<FTransform>> Batches;
    for (const FPart* Part : Group)
    {
        const uint64 Key = FPalette::Swatch(Part->Color, Part->Glow, bStatic, Part->Finish)
            | uint64(Part->Shape) << 40;
        FVector Scale = Part->Size;
        FVector Offset = Part->Center - Pivot;
        if (Part->Shape < Light)
        {
            const auto Bounds = Palette.Meshes[Part->Shape]->GetBounds();
            Scale = Scale / (Bounds.BoxExtent * 2.);
            Offset -= Part->Rotation.RotateVector(Scale * Bounds.Origin);
        }
        else if (Part->Shape < FirstCustom)
        {
            // Bevelled replacement shapes are centered, exactly 100 cm wide.
            Scale *= 0.01;
        }
        Batches.FindOrAdd(Key).Emplace(Part->Rotation, Offset, Scale);
    }
    for (const auto& Batch : Batches)
    {
        UStaticMesh* Mesh = Palette.Resolve(int32(Batch.Key >> 40));
        if (!Mesh) continue;
        auto* Surface = Palette.Surface(Host, Batch.Key & ((uint64(1) << 40) - 1));
        auto* Component = MeshBatch(Host, Parent, Mesh, Surface, bStatic, bAvatar);
        Component->AddInstances(Batch.Value, false, false, false);
        Component->RegisterComponent();
    }
}

static UBoxComponent* AddCollision(AActor* Host, USceneComponent* Parent, const FPart& Part)
{
    // Analytic boxes match authored dimensions regardless of mesh pivot,
    // imported collision, rendering detail settings, or visibility changes.
    auto* Block = Attach<UBoxComponent>(Host, Parent, Part.Tag.IsEmpty());
    Block->SetCanEverAffectNavigation(false);
    Block->SetRelativeLocationAndRotation(Part.Center, Part.Rotation);
    Block->InitBoxExtent(Part.Size * 0.5);
    Block->SetCollisionProfileName(TEXT("BlockAll"));
    Block->SetGenerateOverlapEvents(false);
    Block->CanCharacterStepUpOn = Part.Center.Z + Part.Size.Z * 0.5 <= 1. ? ECB_Yes : ECB_No;
    Block->RegisterComponent();
    return Block;
}

static void AddLantern(AActor* Host, USceneComponent* Parent, const FPart& Part)
{
    // The light row stores radius in width and power in depth.
    auto* Lamp = Attach<UPointLightComponent>(Host, Parent);
    Lamp->SetRelativeLocation(Part.Center);
    Lamp->SetCastShadows(false);
    Lamp->SetUseInverseSquaredFalloff(false);
    Lamp->SetLightFalloffExponent(3.f);
    Lamp->SetAttenuationRadius(float(Part.Size.Y));
    Lamp->SetLightColor(FLinearColor::FromSRGBColor(Part.Color), true);
    Lamp->SetIntensity(float(Part.Size.X) * 0.034f);
    Lamp->RegisterComponent();
}
}

AFrostWorld::AFrostWorld()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickInterval = 1.f / 30.f;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Vespera")));
    GetRootComponent()->SetMobility(EComponentMobility::Static);
}

void AFrostWorld::BeginPlay()
{
    Super::BeginPlay();
    using namespace FrostScenery;

    const bool bRender = GetNetMode() != NM_DedicatedServer;
    USceneComponent* Origin = GetRootComponent();
    TMap<FString, TArray<const FPart*>> Groups;
    TArray<const FPart*> Crowd;
    for (const FPart& Part : Parts())
    {
        if (Part.bSolid)
        {
            UBoxComponent* Block = AddCollision(this, Origin, Part);
            if (Part.Tag.StartsWith(TEXT("N216:")))
            {
                FGate& Gate = Gates.AddDefaulted_GetRef();
                Gate.Block = Block;
                Gate.Bit = FCString::Atoi(*Part.Tag.Mid(5));
            }
        }
        if (bRender && !Part.Tag.StartsWith(TEXT("p"), ESearchCase::CaseSensitive))
        {
            if (Part.Shape == Light)
            {
                AddLantern(this, Origin, Part);
            }
            else if (Part.Tag.StartsWith(TEXT("walk:")))
            {
                Crowd.Add(&Part);
            }
            else
            {
                Groups.FindOrAdd(Part.Tag).Add(&Part);
            }
        }
    }
    if (!bRender)
    {
        SetActorTickEnabled(false);
        return;
    }
    FPalette Palette;
    for (const auto& Group : Groups)
    {
        const bool bStatic = Group.Key.IsEmpty();
        USceneComponent* Parent = Origin;
        if (!bStatic)
        {
            Parent = Attach<USceneComponent>(this, Origin);
            Parent->RegisterComponent();
            if (Group.Key == TEXT("car"))
            {
                Cars = Parent;
            }
            else
            {
                FString Left;
                FString Right;
                if (!Group.Key.Split(TEXT(":"), &Left, &Right) || Left.Len() < 2)
                {
                    UE_LOG(LogTemp, Error, TEXT("Unknown Frostwake tag %s"), *Group.Key);
                    continue;
                }
                const int32 Index = FCString::Atoi(*Left.Mid(1));
                if (Index < 0 || Index >= Frost::Size)
                {
                    continue;
                }
                FCondition& Condition = Conditions.AddDefaulted_GetRef();
                Condition.Group = Parent;
                Condition.Mode = Left[0];
                Condition.Index = Index;
                Condition.Value = FCString::Atoi(*Right);
            }
        }
        AddGeometry(this, Parent, Palette, Group.Value, bStatic, false, FVector::ZeroVector);
        if (!bStatic && Parent != Cars.Get())
        {
            Parent->SetVisibility(false, true);
        }
    }
    // One joint per moving submesh. All walkers share the static mesh and
    // material caches above. Their timing comes from the session clock.
    for (const FPart* Part : Crowd)
    {
        TArray<FString> Spec;
        Part->Tag.ParseIntoArray(Spec, TEXT(":"), false);
        if (Spec.Num()!=5 && Spec.Num()!=6) continue;
        const double HalfLength = FCString::Atod(*Spec[1]);
        if (HalfLength <= 0.) continue;
        const FString Limb = Spec.Num()==6 ? Spec[5] : FString();
        const bool bLeg = Limb==TEXT("l") || Limb==TEXT("r");
        const bool bArm = Limb==TEXT("a") || Limb==TEXT("b");
        const FVector Pivot = FVector::UpVector * (bLeg ? 86. : bArm ? 139. : 0.);
        USceneComponent* Joint = Attach<USceneComponent>(this,Origin);
        Joint->RegisterComponent();
        FWalker& Walk = Walkers.AddDefaulted_GetRef();
        Walk.Joint = Joint;
        Walk.Center = Part->Center + Pivot;
        Walk.Heading = FMath::DegreesToRadians(FCString::Atod(*Spec[2]));
        Walk.Along = FVector(FMath::Sin(Walk.Heading), FMath::Cos(Walk.Heading), 0.) * (100.*HalfLength);
        Walk.Rate = FCString::Atod(*Spec[3]) / HalfLength;
        Walk.Phase = FCString::Atod(*Spec[4]);
        Walk.Swing = (Limb==TEXT("l") || Limb==TEXT("b")) ? 17. : (bArm || bLeg) ? -17. : 0.;

        FPart LocalPart = *Part;
        LocalPart.Center = FVector::ZeroVector;
        LocalPart.Rotation = FQuat::Identity;
        const TArray<const FPart*> One = { &LocalPart };
        AddGeometry(this,Joint,Palette,One,false,false,Pivot);
    }
    AnimateCitizens();
    AddSky();
    AddPetals();
}

void AFrostWorld::AnimateCitizens()
{
    const AGameStateBase* Session = GetWorld()->GetGameState();
    const double Now = Session ? Session->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
    for (const FWalker& Walk : Walkers)
    {
        USceneComponent* Joint = Walk.Joint.Get();
        if (!Joint) continue;
        const double Time = Now + Walk.Phase;
        const double Step = FMath::Sin(Time * 6.);
        const double Route = Time * Walk.Rate;
        const double Turn = FMath::Cos(Route) < 0. ? UE_DOUBLE_PI : 0.;
        const FVector At = Walk.Center + Walk.Along * FMath::Sin(Route)
            + FVector::UpVector * (2.2 * FMath::Abs(Step));
        const FQuat Face(FVector::UpVector, Turn-Walk.Heading);
        const FQuat Stride(FVector::ForwardVector, -FMath::DegreesToRadians(Step*Walk.Swing));
        Joint->SetRelativeLocationAndRotation(At,Face*Stride);
    }
}

void AFrostWorld::ApplyState(const int32* State)
{
    if (!State)
    {
        return;
    }
    // The same host-owned bits remove each portcullis and its collision,
    // including on dedicated servers where no visual groups were built.
    if (OpenGates != State[216])
    {
        OpenGates = State[216];
        for (const FGate& Gate : Gates)
        {
            if (UBoxComponent* Block = Gate.Block.Get())
                Block->SetCollisionEnabled((OpenGates & Gate.Bit) ? ECollisionEnabled::NoCollision
                    : ECollisionEnabled::QueryAndPhysics);
        }
    }
    for (const FCondition& C : Conditions)
    {
        USceneComponent* Group = C.Group.Get();
        const int32 Word = State[C.Index];
        const bool bVisible = C.Mode == 'R' ? Word == C.Value
            : C.Mode == 'B' ? (Word & C.Value) != 0 : (Word & C.Value) == 0;
        if (Group && Group->IsVisible() != bVisible)
        {
            Group->SetVisibility(bVisible, true);
        }
    }
    CarTarget = FMath::Clamp(float(State[1]) / 150.f, 0.f, 1.f);
}

void AFrostWorld::AddSky()
{
    using namespace FrostScenery;
    USceneComponent* Origin = GetRootComponent();

    auto* Sky = Attach<USkyAtmosphereComponent>(this, Origin);
    Sky->RegisterComponent();

    // Late light from the northwest, raking across the terracotta roofs.
    // A cool counterlight retains the painted detail in shaded colonnades.
    auto* Sun = Attach<UDirectionalLightComponent>(this, Origin);
    Sun->SetRelativeRotation(FRotator(-20.65, 138.9, 0.));
    Sun->SetAtmosphereSunLight(true);
    Sun->SetIntensity(6.4f);
    Sun->SetLightColor(FLinearColor(1.f, 0.64f, 0.34f), true);
    Sun->SetLightSourceAngle(1.5f);
    Sun->SetDynamicShadowDistanceMovableLight(15500.f);
    Sun->SetDynamicShadowCascades(4);
    Sun->RegisterComponent();

    auto* Rim = Attach<UDirectionalLightComponent>(this, Origin);
    Rim->SetRelativeRotation(FRotator(-38., -41., 0.));
    Rim->SetAtmosphereSunLight(false);
    Rim->SetIntensity(1.7f);
    Rim->SetLightColor(FLinearColor(0.64f, 0.75f, 1.f), true);
    Rim->SetCastShadows(false);
    Rim->RegisterComponent();

    auto* Haze = Attach<UExponentialHeightFogComponent>(this, Origin);
    Haze->SetRelativeLocation(FVector(0., 0., 280.));
    Haze->SetFogDensity(0.021f);
    Haze->SetFogHeightFalloff(0.085f);
    Haze->SetFogInscatteringColor(FLinearColor(0.64f, 0.49f, 0.39f));
    Haze->SetFogMaxOpacity(0.88f);
    Haze->SetStartDistance(1600.f);
    Haze->SetVolumetricFog(true);
    Haze->SetVolumetricFogAlbedo(FColor(251,231,216));
    Haze->SetVolumetricFogDistance(11000.f);
    Haze->SetVolumetricFogScatteringDistribution(0.25f);
    Haze->RegisterComponent();

    auto* Ambient = Attach<USkyLightComponent>(this, Origin);
    Ambient->SetIntensity(1.1f);
    Ambient->SetLowerHemisphereColor(FLinearColor(0.17f, 0.126f, 0.103f));
    Ambient->RegisterComponent();

    auto* Look = Attach<UPostProcessComponent>(this, Origin);
    Look->bUnbound = true;
    Look->Priority = 5.f;
    FPostProcessSettings& PP = Look->Settings;
    PP.bOverride_AutoExposureMethod = true;
    PP.AutoExposureMethod = AEM_Manual;
    PP.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
    PP.AutoExposureApplyPhysicalCameraExposure = false;
    PP.bOverride_AutoExposureBias = true;
    PP.AutoExposureBias = -0.60f;
    PP.bOverride_BloomIntensity = true;
    PP.BloomIntensity = 0.42f;
    PP.bOverride_VignetteIntensity = true;
    PP.VignetteIntensity = 0.22f;
    PP.bOverride_MotionBlurAmount = true;
    PP.MotionBlurAmount = 0.f;
    Look->RegisterComponent();
}

void AFrostWorld::AddPetals()
{
    using namespace FrostScenery;
    FPalette Palette;
    const uint64 Swatch = FPalette::Swatch(FColor(255, 191, 151), 0.46f, false);
    Petals = MeshBatch(this, GetRootComponent(), Palette.Meshes[Cylinder],
        Palette.Surface(this, Swatch), false, false);
    Petals->SetCastShadow(false);
    FRandomStream Stream(4177);
    constexpr int32 Count = 188;
    PetalSeeds.Reserve(Count);
    PetalTransforms.Reserve(Count);
    for (int32 I = 0; I < Count; ++I)
    {
        PetalSeeds.Emplace(Stream.FRand() * 3000., Stream.FRand() * 3000., Stream.FRand() * 1400.);
        const float Size = Stream.FRandRange(.013f, .037f);
        PetalTransforms.Emplace(FRotator(-12., 35., 15.).Quaternion(),
            FVector(0., 0., -2000.), FVector(Size, Size * 1.65f, Size * .12f));
    }
    Petals->AddInstances(PetalTransforms, false, false, false);
    Petals->RegisterComponent();
}

void AFrostWorld::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    AnimateCitizens();
    if (Cars && CarProgress != CarTarget)
    {
        // Smooth network samples. A rejoining warden sees the current rescue.
        CarProgress = FMath::Abs(CarProgress - CarTarget) > 0.08f
            ? CarTarget : FMath::FInterpConstantTo(CarProgress, CarTarget, DeltaSeconds, 1.f / 12.f);
        const float Ease = CarProgress * CarProgress * (3.f - 2.f * CarProgress);
        Cars->SetRelativeLocation(FVector(-4500., 0., -540.) * Ease);
    }

    const APlayerController* Local = GetWorld()->GetFirstPlayerController();
    if (!Petals || !Local || !Local->PlayerCameraManager)
    {
        return;
    }
    // Orchard petals tumble through moving air. Wrap a world-space field
    // around the viewer while preserving each petal's trajectory.
    const FVector Eye = Local->PlayerCameraManager->GetCameraLocation();
    const double Time = GetWorld()->GetTimeSeconds();
    const double Gust = 84. * FMath::Sin(Time * 0.73);
    auto Wrap = [](double Value, double Period)
    {
        return Value - Period * FMath::FloorToDouble(Value / Period + 0.5);
    };
    for (int32 I = 0; I < PetalSeeds.Num(); ++I)
    {
        const FVector& Seed = PetalSeeds[I];
        const FVector Offset(
            Wrap(Seed.X + Time * 71. + Gust - Eye.X, 3000.),
            Wrap(Seed.Y + Time * (29. + I % 19) - Eye.Y, 3000.),
            Wrap(Seed.Z - Time * (29. + I % 35) + 14. * FMath::Sin(Time * 1.8 + I) - Eye.Z, 1400.));
        FVector Location = Eye + Offset;
        if (Offset.SizeSquared() < 150. * 150. || Location.Z < 4.)
        {
            Location.Z = -2000.;
        }
        PetalTransforms[I].SetLocation(Location);
        PetalTransforms[I].SetRotation(FRotator(54. * FMath::Sin(Seed.X + Time * 2.),
            Time * (73. + I % 37) + Seed.Y, 28. * FMath::Sin(Time + I)).Quaternion());
    }
    Petals->BatchUpdateInstancesTransforms(0, PetalTransforms, false, true, true);
}

UFrostAvatarRig::UFrostAvatarRig()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickInterval = 1.f / 30.f;
}

void UFrostAvatarRig::TickComponent(float DeltaTime, ELevelTick TickType,
    FActorComponentTickFunction* ThisTickFunction)
{
    Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
    if (Pivots.Num() != 4 || !GetOwner())
    {
        return;
    }
    const float Speed = FMath::Clamp(float(GetOwner()->GetVelocity().Size2D()) / 600.f, 0.f, 1.f);
    Pace = FMath::FInterpTo(Pace, Speed, DeltaTime, 12.f);
    Phase = FMath::Fmod(Phase + DeltaTime * (6.f + Pace * 7.f), 2.f * PI);
    const float Angle = FMath::Sin(Phase) * Pace;
    constexpr float Swing[] = {0.56f, -0.56f, -0.40f, 0.40f};
    for (int32 I = 0; I < 4; ++I)
    {
        Pivots[I]->SetRelativeRotation(FQuat(FVector::ForwardVector, Swing[I] * Angle));
    }
}

USceneComponent* AFrostWorld::BuildAvatar(AActor* Host, USceneComponent* Parent, int32 Slot)
{
    using namespace FrostScenery;
    if (!Host || !Parent || Host->GetNetMode() == NM_DedicatedServer)
    {
        return nullptr;
    }

    auto* Rig = Attach<UFrostAvatarRig>(Host, Parent);
    Rig->SetRelativeRotation(FRotator(0., -90., 0.));
    Rig->RegisterComponent();
    const FString Prefix = Slot == 0 ? TEXT("p0") : TEXT("p1");
    TMap<FString, TArray<const FPart*>> Groups;
    for (const FPart& Part : Parts())
    {
        if (Part.Tag.StartsWith(Prefix, ESearchCase::CaseSensitive))
        {
            Groups.FindOrAdd(Part.Tag).Add(&Part);
        }
    }

    FPalette Palette;
    AddGeometry(Host, Rig, Palette, Groups.FindOrAdd(Prefix), false, true, FVector::ZeroVector);
    const TCHAR* Suffixes[] = { TEXT(":L"), TEXT(":R"), TEXT(":A"), TEXT(":B") };
    for (int32 I = 0; I < 4; ++I)
    {
        const FVector Pivot(0., 0., I < 2 ? 86. : 139.);
        auto* Joint = Attach<USceneComponent>(Host, Rig);
        Joint->SetRelativeLocation(Pivot);
        Joint->RegisterComponent();
        Rig->Pivots.Add(Joint);
        AddGeometry(Host, Joint, Palette, Groups.FindOrAdd(Prefix + Suffixes[I]), false, true, Pivot);
    }
    return Rig;
}
