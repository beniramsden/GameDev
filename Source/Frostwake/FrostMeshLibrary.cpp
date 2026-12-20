#include "FrostMeshLibrary.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "MeshDescription.h"
#include "MeshUVChannelInfo.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "StaticMeshAttributes.h"

namespace FrostScenery
{
namespace
{
struct FSourceGeometry
{
    TArray<FVector3f> Positions;
    TArray<FVector3f> Normals;
    TArray<FVector4f> Colors;
    TArray<int32> Indices;

    void AddTriangle(int32 A, int32 B, int32 C)
    {
        if (A == B || B == C || A == C) return;
        Indices.Add(A);
        Indices.Add(B);
        Indices.Add(C);
    }

    // Only for convex trim centered at the origin. UE sees clockwise
    // triangles from the outside, with the normal pointing towards the eye.
    void ConvexFace(int32 A, int32 B, int32 C)
    {
        const FVector3f Cross = FVector3f::CrossProduct(
            Positions[B] - Positions[A], Positions[C] - Positions[A]);
        if (FVector3f::DotProduct(Cross, Positions[A]) > 0.f) Swap(B, C);
        AddTriangle(A, B, C);
    }

    void Quad(int32 A, int32 B, int32 C, int32 D)
    {
        ConvexFace(A, B, C);
        ConvexFace(A, C, D);
    }
};

// A single 44-triangle bevelled block makes the masonry and timber trim
// catch the low sun. Each face remains planar until the bevel begins.
static FSourceGeometry MakeDressedBlock()
{
    FSourceGeometry G;
    for (int32 Corner = 0; Corner < 8; ++Corner)
    {
        const FVector3f S((Corner & 1) ? 1.f : -1.f, (Corner & 2) ? 1.f : -1.f, (Corner & 4) ? 1.f : -1.f);
        for (int32 Axis = 0; Axis < 3; ++Axis)
        {
            FVector3f N(0.f, 0.f, 0.f);
            N[Axis] = S[Axis];
            G.Positions.Add(S * 48.35f + N * 1.65f);
            G.Normals.Add(N);
        }
        G.ConvexFace(Corner*3, Corner*3+1, Corner*3+2);
    }
    for (int32 Axis = 0; Axis < 3; ++Axis)
    {
        const int32 U = (Axis+1)%3, V = (Axis+2)%3;
        for (int32 Side = 0; Side < 2; ++Side)
        {
            const int32 A = (Side << Axis)*3 + Axis;
            G.Quad(A, A+(3<<U), A+(3<<U)+(3<<V), A+(3<<V));
        }
        for (int32 Corner = 0; Corner < 8; ++Corner)
        {
            if (Corner & (1<<Axis)) continue;
            const int32 A = Corner*3, B = A+(3<<Axis);
            G.Quad(A+U, A+V, B+V, B+U);
        }
    }
    return G;
}

static FSourceGeometry MakeTurnedCylinder()
{
    FSourceGeometry G;
    constexpr int32 Sides = 24;
    for (int32 Ring = 0; Ring < 4; ++Ring)
    {
        const bool bCap = Ring == 0 || Ring == 3;
        const float Sign = Ring < 2 ? -1.f : 1.f;
        for (int32 I = 0; I < Sides; ++I)
        {
            const float Angle = 2.f * PI * float(I) / float(Sides);
            const FVector3f Radial(FMath::Cos(Angle), FMath::Sin(Angle), 0.f);
            const FVector3f Axis(0.f, 0.f, Sign);
            G.Normals.Add(bCap ? Axis : Radial);
            G.Positions.Add(Radial * (bCap ? 47.f : 50.f) + Axis * (bCap ? 50.f : 47.f));
        }
    }
    for (int32 J = 0; J < 3; ++J)
    {
        for (int32 I = 0; I < Sides; ++I)
        {
            const int32 A = J*Sides+I, B = J*Sides+(I+1)%Sides;
            G.Quad(A,B,B+Sides,A+Sides);
        }
    }
    for (int32 I = 1; I < Sides-1; ++I)
    {
        G.ConvexFace(0,I,I+1);
        G.ConvexFace(Sides*3,Sides*3+I,Sides*3+I+1);
    }
    return G;
}

static bool Decode(const FJsonObject& Data, FSourceGeometry& G)
{
    const auto& P = Data.GetArrayField(TEXT("p"));
    const auto& N = Data.GetArrayField(TEXT("n"));
    const auto& C = Data.GetArrayField(TEXT("c"));
    const auto& I = Data.GetArrayField(TEXT("i"));
    if (P.Num() < 9 || P.Num()%3 || I.Num()%3 || N.Num() != P.Num()
        || (!C.IsEmpty() && C.Num() != P.Num())) return false;
    const int32 Count = P.Num()/3;
    G.Positions.Reserve(Count);
    G.Normals.Reserve(Count);
    if (!C.IsEmpty()) G.Colors.Reserve(Count);
    G.Indices.Reserve(I.Num());
    for (int32 J = 0; J < P.Num(); J += 3)
    {
        // Exchange east and north to enter UE axes. This reflection also
        // turns source CCW faces into UE clockwise faces. Do not reverse I.
        G.Positions.Emplace(float(P[J+1]->AsNumber()*100.), float(P[J]->AsNumber()*100.),
            float(P[J+2]->AsNumber()*100.));
        FVector3f Normal(float(N[J+1]->AsNumber()), float(N[J]->AsNumber()), float(N[J+2]->AsNumber()));
        if (!Normal.Normalize()) Normal = FVector3f(0.f,0.f,1.f);
        G.Normals.Add(Normal);
        if (!C.IsEmpty())
        {
            const FColor Pigment(uint8(C[J]->AsNumber()), uint8(C[J+1]->AsNumber()), uint8(C[J+2]->AsNumber()));
            const FLinearColor Albedo = FLinearColor::FromSRGBColor(Pigment);
            G.Colors.Emplace(Albedo.R, Albedo.G, Albedo.B, 1.f);
        }
    }
    for (int32 J = 0; J < I.Num(); J += 3)
    {
        const int32 A = int32(I[J]->AsNumber()), B = int32(I[J+1]->AsNumber()), D = int32(I[J+2]->AsNumber());
        if (!G.Positions.IsValidIndex(A) || !G.Positions.IsValidIndex(B) || !G.Positions.IsValidIndex(D))
            return false;
        // Detailed cap seams may share a point after export quantization.
        // Do not submit their zero-area triangles to the mesh builder.
        const FVector3f Cross = FVector3f::CrossProduct(
            G.Positions[B]-G.Positions[A], G.Positions[D]-G.Positions[A]);
        if (Cross.SizeSquared() > 1.e-20f) G.AddTriangle(A,B,D);
    }
    return !G.Indices.IsEmpty();
}

// Only immutable numeric data is cached. Exiting PIE or changing levels can
// collect the transient render resources with their instanced components.
struct FSourceLibrary
{
    TArray<FSourceGeometry> Forms;
    TMap<FString,int32> Names;

    FSourceLibrary()
    {
        Forms.Add(MakeDressedBlock());
        Forms.Add(MakeTurnedCylinder());
        FString Json;
        const FString File = FPaths::ProjectContentDir() / TEXT("Data/Meshes.json");
        TSharedPtr<FJsonObject> Root;
        if (!FFileHelper::LoadFileToString(Json,*File)
            || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Root)
            || !Root.IsValid())
        {
            UE_LOG(LogTemp, Error, TEXT("Cannot load Vespera geometry from %s"), *File);
            return;
        }
        for (const auto& Entry : Root->Values)
        {
            const auto& Data = Entry.Value->AsObject();
            FSourceGeometry G;
            if (Data.IsValid() && Decode(*Data,G))
            {
                const int32 Index = Forms.Add(MoveTemp(G));
                Names.Add(Entry.Key, DressedBlock + Index);
            }
            else UE_LOG(LogTemp, Error, TEXT("Invalid mesh data for %s"), *Entry.Key);
        }
    }
};

static const FSourceLibrary& Library()
{
    static const FSourceLibrary Source;
    return Source;
}
}

int32 FindShape(const FString& Kind)
{
    if (Kind == TEXT("box")) return Box;
    if (Kind == TEXT("cyl")) return Cylinder;
    if (Kind == TEXT("cone")) return Cone;
    if (Kind == TEXT("ball")) return Sphere;
    if (Kind == TEXT("light")) return Light;
    if (const int32* Id = Library().Names.Find(Kind)) return *Id;
    return INDEX_NONE;
}

UStaticMesh* BuildShape(int32 Id, UMaterialInterface* Surface)
{
    const int32 Index = Id - DressedBlock;
    const auto& Forms = Library().Forms;
    if (!Forms.IsValidIndex(Index)) return nullptr;
    const FSourceGeometry& G = Forms[Index];
    FMeshDescription Description;
    FStaticMeshAttributes Attributes(Description);
    Attributes.Register();
    auto Positions = Attributes.GetVertexPositions();
    auto Normals = Attributes.GetVertexInstanceNormals();
    auto Tangents = Attributes.GetVertexInstanceTangents();
    auto Signs = Attributes.GetVertexInstanceBinormalSigns();
    auto Colors = Attributes.GetVertexInstanceColors();
    auto UV = Attributes.GetVertexInstanceUVs();
    UV.SetNumChannels(1);
    Description.ReserveNewVertices(G.Positions.Num());
    Description.ReserveNewVertexInstances(G.Positions.Num());
    Description.ReserveNewTriangles(G.Indices.Num()/3);

    UStaticMesh* Mesh = NewObject<UStaticMesh>(GetTransientPackage(), NAME_None, RF_Transient);
    FStaticMaterial& Slot = Mesh->GetStaticMaterials().AddDefaulted_GetRef();
    Slot.MaterialInterface = Surface;
    Slot.MaterialSlotName = FName(TEXT("Paint"));
    // Runtime meshes bypass the editor's UV density pass. Supply the one
    // metre per UV used by UV0, including when running a packaged client.
    Slot.UVChannelData = FMeshUVChannelInfo(100.f);
    const FPolygonGroupID Group = Description.CreatePolygonGroup();
    Attributes.GetPolygonGroupMaterialSlotNames()[Group] = Slot.MaterialSlotName;

    TArray<FVertexInstanceID> Points;
    Points.Reserve(G.Positions.Num());
    for (int32 J = 0; J < G.Positions.Num(); ++J)
    {
        const FVertexID Vertex = Description.CreateVertex();
        const FVertexInstanceID Point = Description.CreateVertexInstance(Vertex);
        Points.Add(Point);
        const FVector3f& P = G.Positions[J];
        const FVector3f& N = G.Normals[J];
        const FVector3f Axis = FMath::Abs(N.Z) > 0.9f ? FVector3f(0.f,1.f,0.f) : FVector3f(0.f,0.f,1.f);
        Positions[Vertex] = P;
        Normals[Point] = N;
        Tangents[Point] = FVector3f::CrossProduct(Axis,N).GetSafeNormal();
        Signs[Point] = 1.f;
        Colors[Point] = G.Colors.IsEmpty() ? FVector4f(1.f,1.f,1.f,1.f) : G.Colors[J];
        UV.Set(Point,0,FVector2f(P.X,P.Y)*0.01f);
    }
    for (int32 J = 0; J < G.Indices.Num(); J += 3)
    {
        const FVertexInstanceID Corners[] = {Points[G.Indices[J]],Points[G.Indices[J+1]],Points[G.Indices[J+2]]};
        Description.CreateTriangle(Group,MakeArrayView(Corners),nullptr);
    }

    UStaticMesh::FBuildMeshDescriptionsParams Settings;
    Settings.bFastBuild = true;
    Settings.bBuildSimpleCollision = false;
    Settings.bCommitMeshDescription = false;
    Settings.bMarkPackageDirty = false;
    TArray<const FMeshDescription*> Levels;
    Levels.Add(&Description);
    if (!Mesh->BuildFromMeshDescriptions(Levels,Settings))
    {
        UE_LOG(LogTemp, Error, TEXT("Failed to construct Vespera mesh %d"), Id);
        return nullptr;
    }
    return Mesh;
}
}
