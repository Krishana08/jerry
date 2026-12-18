import fs from 'fs';
import path from 'path';
import { Config } from '@remotion/cli/config';

const headlessShell =
  'C:\\Users\\brije\\.cache\\hyperframes\\chrome\\chrome-headless-shell\\win64-158.0.8127.107\\chrome-headless-shell-win64\\chrome-headless-shell.exe';
const msEdge = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
if (fs.existsSync(headlessShell)) {
  Config.setBrowserExecutable(headlessShell);
} else if (fs.existsSync(msEdge)) {
  Config.setBrowserExecutable(msEdge);
}

Config.setVideoImageFormat('jpeg');
Config.setOverwriteOutput(true);
Config.setPixelFormat('yuv420p');
Config.setCodec('h264');

Config.overrideWebpackConfig((currentConfiguration) => {
  const sharedNodeModules = path.resolve(
    __dirname,
    '../cleopatra_vespera/node_modules'
  );
  return {
    ...currentConfiguration,
    resolve: {
      ...currentConfiguration.resolve,
      modules: [
        ...(currentConfiguration.resolve?.modules ?? ['node_modules']),
        sharedNodeModules,
      ],
    },
  };
});
