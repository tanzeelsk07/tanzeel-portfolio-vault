// Example HLSL snippet for Niagara Custom Scratch Pad (illustrative)
float3 ComputeEmberCurl(float3 Pos, float Time, float Turbulence, float Gravity)
{
    float nX = sin(Pos.y * 0.014 + Time * 1.35) * cos(Pos.z * 0.011);
    float nY = cos(Pos.x * 0.012 - Time * 0.92);
    float nZ = sin(Pos.x * 0.010 + Pos.y * 0.013 + Time * 1.10);
    return float3(nX, nY, nZ) * Turbulence + float3(0.0, -Gravity, 0.0);
}
