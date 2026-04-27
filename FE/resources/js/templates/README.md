# FE Starter Templates

This folder contains reusable Vue templates for new features.

## Template Set: `feature/`

- `featureService.js` - API request layer
- `useFeature.js` - state and business logic composable
- `FeaturePanel.vue` - presentational UI component
- `FeaturePage.vue` - page wrapper that binds composable + panel

## How to use

1. Copy all files from `templates/feature/`.
2. Rename:
   - `Feature` -> your feature name (e.g., `Settings`, `Profile`, `Notification`)
   - `feature` -> your feature key in camelCase (e.g., `settings`, `profile`)
3. Update API endpoints in `featureService.js`.
4. Register your new page in `App.vue`.
5. Verify with `npm run build`.
