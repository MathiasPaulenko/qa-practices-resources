import { fetchUser } from './mocked-client.js';

export async function loadUser(): Promise<{ id: number }> {
  return fetchUser();
}
