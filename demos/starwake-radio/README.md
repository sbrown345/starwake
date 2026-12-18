# Starwake Radio

Play all five [Starwake](../starwake/) race arrangements in Garmin's music player with the game closed. Each track lasts 96 seconds. The export removes the one-second overlap used for racing.

## Listen with My Music

Run this from the repository root with Bun and FFmpeg with libmp3lame installed.

```sh
bun demos/starwake-radio/export.ts
```

1. Open `demos/starwake-radio/bin/album/`. Play `Starwake.m3u` locally or transfer the five tagged MP3s.
2. Connect the watch over USB. In [Garmin Express](https://www8.garmin.com/manuals/webhelp/GUID-708A8F4D-9A78-49CF-9528-DE109BBCC472/EN-US/GUID-CD4439DF-46FF-4279-A8D5-8DA61C87A4EB.html), select the watch, **Music**, the five songs, then **Send to Device**.
3. Disconnect the watch. Open [Music Providers](https://www8.garmin.com/manuals/webhelp/GUID-708A8F4D-9A78-49CF-9528-DE109BBCC472/EN-US/GUID-DF018310-524F-4B2C-AD10-94D4CA28253B.html), choose **My Music**, and play the **Starwake Racing** album.

## Sync over Wi-Fi with Starwake Radio

The optional [Audio Content Provider](https://developer.garmin.com/connect-iq/articles/connect-iq-basics/App_Types.html#audio-content-providers) targets the fēnix 9 Pro 51 mm. It needs its own HTTPS directory for the initial download. Once the songs are on the watch, you can listen offline.

1. Follow the [SDK setup](../../README.md#build-the-game). Choose a directory on a private network the watch can reach over Wi-Fi. Use a certificate the watch trusts. Restrict access at the network level. The URL is readable in the app, so keep credentials and tokens out of it.
2. Replace the example URL below. The export writes the album and creates `bin/config/Album.mc` for both builds. Nothing uploads automatically.

```sh
bun demos/starwake-radio/export.ts https://music.example.org/starwake/
mkdir -p demos/starwake-radio/bin/release
(cd demos/starwake-radio && monkeyc -f release.jungle -d fenix9pro51mm -y "$CIQ_KEY" -r -l 3 -o bin/release/Radio.prg)
```

3. Serve the five MP3s at that URL with their original names, ID3 tags, and `Content-Type: audio/mpeg`. Keep the configuration and build files off the server.
4. [Sideload](https://github.com/sbrown345/monkeyjump/blob/576c95ff8878b9d7c586fe42549083555d1fdbdd/skills/monkeyjump/watch.md) `demos/starwake-radio/bin/release/Radio.prg`. Disconnect the watch and choose **Music Providers > Starwake Radio > Sync album**.
5. Choose any downloaded track to start the looping playlist. Use the watch's play, pause, previous, and next controls. After an interruption, **Sync album** downloads only missing tracks.

Monkeyjump can build this provider but cannot run Garmin's media player. Wi-Fi sync and native playback still need a watch test.
