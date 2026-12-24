#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <vector>

using namespace std;
struct V {
  float x, y, z;
  V operator+(V q) const { return {x + q.x, y + q.y, z + q.z}; }
  V operator-(V q) const { return {x - q.x, y - q.y, z - q.z}; }
  V operator*(V q) const { return {x * q.x, y * q.y, z * q.z}; }
  V operator*(float k) const { return {k * x, k * y, k * z}; }
  float dot(V q) const { return x * q.x + y * q.y + z * q.z; }
  V norm() const { return *this * (1.0f / sqrtf(dot(*this))); }
};
template <typename T>
T mix(T a, T b, float t) {
  return a + (b - a) * t;
}
float sat(float x) {
  return max(0.0f, min(x, 1.0f));
}
float sm(float x) {
  x = sat(x);
  return x * x * (3 - 2 * x);
}
float sm(float a, float b, float x) {
  return sm((x - a) / (b - a));
}
float hash3(int x, int y, int z) {
  uint32_t a = (x * 0x6c8e9cf5u ^ y * 0x27d4eb2du ^ z * 0xb53910cdu);
  a ^= a >> 16;
  a *= 0x7feb352du;
  a ^= a >> 15;
  a *= 0x846ca68bu;
  a ^= a >> 16;
  return (a >> 8) * (1.0f / 16777216.0f);
}
float noise(V p) {
  int x = floorf(p.x), y = floorf(p.y), z = floorf(p.z);
  float u = sm(p.x - x), v = sm(p.y - y), w = sm(p.z - z);
  auto layer = [&](int h) {
    return mix(mix(hash3(x, y, h), hash3(x + 1, y, h), u),
               mix(hash3(x, y + 1, h), hash3(x + 1, y + 1, h), u), v);
  };
  return mix(layer(z), layer(z + 1), w);
}
float fbm(V p, int n) {
  float a = 0.52f, s = 0;
  for (int k = 0; k < n; k++) {
    s += a * noise(p);
    p = V{1.85f * p.x + 0.94f * p.y, 1.85f * p.y - 0.94f * p.x, 2.04f * p.z} + V{20.525f, 9.12f, 3.32f};
    a *= 0.51f;
  }
  return s;
}
V sun = V{0.18f, 1.0f, 0.122f}.norm();
float density(V p, int n) {
  float h = p.z - 2.3f;
  return sm(0.04f, 0.86f, h) * sm(1.35f, 0.42f, h) *
         max(0.f, fbm(p * V{0.53f, 0.61f, 0.9f} + V{4.3f, 1.46f, 23.5f}, n) - 0.50f) * 5.5f;
}
V radiance(V d, int x, int y) {
  V base = {0.21f, 0.19f, 0.32f};
  if (d.z < -0.05f) return mix(V{0.025f, 0.037f, 0.075f}, base, expf((d.z + 0.05f) * 11));
  float z = d.z, c = max(0.f, d.dot(sun)), da = sqrtf(max(0.f, 2 - 2 * c));
  V horizon = mix(V{0.93f, 0.46f, 0.39f}, V{3.5f, 1.34f, 0.39f}, powf(c, 5.f));
  V blue = mix(V{0.24f, 0.30f, 0.56f}, V{0.014f, 0.055f, 0.162f}, sm(0, 0.66f, z));
  V sky = mix(horizon, blue, sm(0.035f, 0.355f, z));
  V glow = {1.0f, 0.53f, 0.21f};
  sky = sky + glow * (1.32f * powf(c, 9) + 3.15f * powf(c, 51) + 7.8f * powf(c, 340));
  V high = d * (1.f / (max(0.035f, z) + .025f)) + V{1.35f, 1.22f, 13.67f};
  high = high * V{0.6f, 2.5f, 0.55f};
  high.y += fbm(high * 0.67f, 4);
  float veil = sm(.54f, .84f, fbm(high, 8)) * sm(.05f, .16f, z);
  sky = sky + V{2.6f, 1.4f, 1.1f} * (veil * (0.22f + powf(c, 4)));
  V atmosphere = sky;
  sky = sky + V{80, 55, 26} * sm(0.038f, 0.037f, da);
  if (z > 0.037f) {
    float dz = 1.36f / 32;
    float ds = dz / (z + 0.018f);
    V sum = {0, 0, 0};
    float trans = 1.f;
    float jitter = hash3(x, y, 9);
    for (int i = 0; i < 32; i++) {
      V p = d * ((2.3f + dz * (i + jitter)) / z);
      float sigma = density(p, 7);
      if (sigma < .0005f) continue;
      float shade = 0;
      float step = .14f;
      for (int j = 0; j < 6; j++) {
        p = p + sun * step;
        shade += density(p, 5) * step;
        step *= 1.53f;
      }
      float scattering = expf(-5.5f * shade);
      V amb = mix(V{.078f, .081f, .18f}, V{.55f, .51f, .68f}, i / 32.f);
      float fwd = powf(c, 12.f) + 3 * powf(c, 87.f);
      V lit = amb + V{1.74f, .78f, .39f} * ((.75f + fwd * 2.2f) * scattering + 0.1f * expf(-shade));
      float a = 1 - expf(-5.2f * ds * sigma);
      sum = sum + lit * (trans * a);
      trans *= 1 - a;
      if (trans < .002f) break;
    }
    sky = mix(sky, sum + sky * trans, sm(.037f, .145f, z) * .90f);
    sky = sky + atmosphere * (.03f * sm(.16f, .08f, z));
  }
  return mix(base, sky, sm(-.05f, .045f, z));
}
int main(int argc, char** argv) {
  int W = argc > 1 ? atoi(argv[1]) : 6144, H = W / 2;
  vector<V> pixels(W * H);
#pragma omp parallel for schedule(dynamic, 4)
  for (int y = 0; y < H; y++) {
    float angle = M_PI * (0.5 - (y + 0.5) / H);
    float r = cosf(angle), z = sinf(angle);
    for (int x = 0; x < W; x++) {
      float theta = 2 * M_PI * (.5 - (x + .5) / W);
      pixels[W * y + x] = radiance({cosf(theta) * r, sinf(theta) * r, z}, x, y);
    }
  }
  fwrite(pixels.data(), sizeof(V), W * H, stdout);
}
