// jest.config.js — Jest 30.5.2
// Plain-JS demo config. For TypeScript, add the ts-jest preset as shown in the guide.
export default {
  testEnvironment: 'node',
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/src/$1',
  },
  testPathIgnorePatterns: ['/node_modules/', '/migration-probes/'],
};
