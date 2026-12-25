// Libraries used by sync. Rebuild src/vendor.js after changing this file:
//   npm i @noble/curves@2.5.2 @noble/hashes@2.5.1 qrcode-generator@2.0.4 jsqr@1.4.0 esbuild
//   npx esbuild src/vendor-entry.mjs --bundle --minify --format=iife --charset=ascii --legal-comments=none --outfile=src/vendor.js
import { schnorr } from "@noble/curves/secp256k1.js";
import { bytesToHex } from "@noble/hashes/utils.js";
import qrcode from "qrcode-generator";
import jsQR from "jsqr";
window.TaskMapLib = { schnorr, hex: bytesToHex, qr: qrcode, readQR: (d, w, h) => jsQR(d, w, h, { inversionAttempts: "dontInvert" }) };
