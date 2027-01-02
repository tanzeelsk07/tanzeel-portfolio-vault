// Niagara Custom HLSL Scratch Pad: divergence-free style ember curl turbulence with thermal buoyancy.
// Inputs: Pos (world cm), Time (seconds), Turbulence (scalar), Gravity (cm/s^2), Buoyancy (cm/s^2), Wind (float3).

#ifndef COMBAT_EMBER_CURL_NOISE_HLSL
#define COMBAT_EMBER_CURL_NOISE_HLSL

float3 HashSinBasis(float3 P, float Time)
{
    const float FrequencyA = 0.014;
    const float FrequencyB = 0.011;
    const float FrequencyC = 0.013;

    float Nx = sin(P.y * FrequencyA + Time * 1.35) * cos(P.z * FrequencyB - Time * 0.42);
    float Ny = cos(P.x * 0.012 - Time * 0.92) * sin(P.z * 0.009 + Time * 0.65);
    float Nz = sin(P.x * 0.010 + P.y * FrequencyC + Time * 1.10);
    return float3(Nx, Ny, Nz);
}

float3 ComputeEmberCurl(
    float3 Pos,
    float Time,
    float Turbulence,
    float Gravity,
    float Buoyancy = 18.0,
    float3 Wind = float3(0.0, 0.0, 0.0))
{
    const float Eps = 2.0;
    float3 Dx = HashSinBasis(Pos + float3(Eps, 0.0, 0.0), Time) - HashSinBasis(Pos - float3(Eps, 0.0, 0.0), Time);
    float3 Dy = HashSinBasis(Pos + float3(0.0, Eps, 0.0), Time) - HashSinBasis(Pos - float3(0.0, Eps, 0.0), Time);
    float3 Dz = HashSinBasis(Pos + float3(0.0, 0.0, Eps), Time) - HashSinBasis(Pos - float3(0.0, 0.0, Eps), Time);

    // Approximate curl (dFz/dy - dFy/dz, dFx/dz - dFz/dx, dFy/dx - dFx/dy) for low-cost GPU smoke/embers.
    float3 Curl = float3(
        (Dy.z - Dz.y) / (2.0 * Eps),
        (Dz.x - Dx.z) / (2.0 * Eps),
        (Dx.y - Dy.x) / (2.0 * Eps));

    float3 Force = Curl * (Turbulence * 42.0) + Wind;
    Force.z += (Buoyancy - Gravity);
    return Force;
}

float ComputeOverdrawFade(float CameraDistCm, float NearFadeCm, float FarCullCm)
{
    float NearAlpha = saturate((CameraDistCm - 15.0) / max(1.0, NearFadeCm));
    float FarAlpha = 1.0 - saturate((CameraDistCm - FarCullCm * 0.75) / max(1.0, FarCullCm * 0.25));
    return NearAlpha * FarAlpha;
}

#endif
