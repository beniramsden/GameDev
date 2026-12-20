#pragma once

#include "CoreMinimal.h"

class UStaticMesh;
class UMaterialInterface;

namespace FrostScenery
{
enum EShape : int32 { Box, Cylinder, Cone, Sphere, Light, DressedBlock, TurnedCylinder, FirstCustom };

// IDs are local to this process and are never sent over the network.
int32 FindShape(const FString& Kind);
UStaticMesh* BuildShape(int32 Id, UMaterialInterface* Surface);
}
