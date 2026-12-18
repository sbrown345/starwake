import { loadProfile } from "../../tools/monkeyjump/src/sim/profile.ts";

export const reviewHz = 60;

export function reviewProfile() {
  const profile = loadProfile();
  for (const key of Object.keys(profile.costs)) profile.costs[key] = { us: 0, source: "estimate" };
  profile.costs.frameMin = { us: 1e6 / reviewHz, source: "estimate" };
  return profile;
}
