# Connecting a camera or recorder

Select your brand. Examples use fictional data. Menus vary by model and firmware.

## Getting started

1. Connect the PC and device to a trusted local network. Check model support for RTSP, the private IPv4 address and the RTSP port.
2. Select **Connect** on an empty panel or **Settings** on an existing one. Name the source, select a profile and enter the address. Change the initial port 554 if needed.
3. For recorders, enter the recorder address and an enabled channel. Select **High** or **Low** quality.
4. Enter a local device account with live viewing permissions in the separate fields. Select **No authentication** only for an authorized open stream.
5. Select **Remember in Windows** if desired. Click **Connect** and wait for **Live** before closing. Use another panel or **Add camera** for the next source.

Double-click to expand. **Esc** restores the grid, **F11** shows video only and **M** mutes all. Each panel has pause, audio, reconnect and manual PNG snapshot controls.

## TP-Link Tapo

1. In the Tapo app open the camera, then the gear icon and **Advanced Settings → Camera Account**. Set up or verify the local camera login. Your TP-Link ID signs in to the cloud.
2. Find the IP in device information or the router's DHCP list. Select **TP-Link Tapo**, enter the address and the RTSP port, usually **554**.
3. **High** uses `/stream1`. **Low** uses `/stream2`. Enter the camera account and click **Connect**.
4. Repeat for each IP. If playback fails, close competing viewers and try Low. Check RTSP support especially on battery models.

Two Tapo C310 cameras were reported working on Windows with RC2, including reopening the viewer.

[TP-Link RTSP and ONVIF guide](https://www.tp-link.com/cac/support/faq/2680/)

## Hikvision

1. Check the RTSP port in device network settings. Some configurations use **554** or **10554**. Use the value shown by the device and keep authentication enabled.
2. Select **Hikvision / HiLook**. Use channel 1 for a standalone camera. For a DVR/NVR use its IP, a local account with live viewing rights and the assigned channel.
3. For channel 2 enter **2**. High uses `/Streaming/Channels/201` and Low uses `/Streaming/Channels/202`. Click **Connect**.
4. Check channel mapping if the picture is wrong. If the firmware requires a different case, select **Custom RTSP** and enter the exact path, for example `/Streaming/channels/201`.

[Hikvision RTSP format](https://supportusa.hikvision.com/support/solutions/articles/17000129064-how-do-i-get-my-rtsp-stream-)

## HiLook

1. For analog cameras use the DVR address. On supported NVRs check **Configuration → Network → General → More Settings** or the ports section. Note the recorder's LAN IP and RTSP port.
2. Select **Hikvision / HiLook**. Enter the recorder address, port and local login. Check live permissions for that channel.
3. Channel 1 on High uses `/Streaming/Channels/101`. Click **Connect**. For another panel keep the same IP and port and select channel 2.
4. Check the recorder's own live display, permissions and substream if only one channel fails. Verify the shared Hikvision path convention in your device manual.

[HiLook NVR example manual, section 6.2.4](https://assets.hikvision.com/prd/public/all/doc/m000141869/UD34769B_Baseline_HiLook_Network-Video-Recorder_User-Manual_V4.76.000_20240604.PDF#page=56)

## Dahua

1. Open the device's **Network → Connection** or **Port** section. Find the local address and RTSP port, usually **554**. HTTP is for web access.
2. Select **Dahua** and enter the address, port and device login. Use channel 1 for a standalone camera or the assigned DVR/NVR channel.
3. Channel 2 on High uses `/cam/realmonitor?channel=2&subtype=0`. Low uses `/cam/realmonitor?channel=2&subtype=1`. Click **Connect**.
4. If only High works, check whether the substream is enabled and accessible.

[Dahua network guide](https://dahuawiki.com/images/Files/Manuals/IPC/Dahua%2BNetwork%2BCamera%2BWeb3.0%2BOperation%2BManual_V1.0.0.pdf#page=72) · [RTSP parameters](https://dahuawiki.com/images/7/76/IVSS_User%27s_Manual_V3.0.1.pdf#page=64)

## Reolink

1. Check RTSP support. In Reolink Client look under **Network → Advanced → Server Settings**. On an NVR look for **Network → Advanced → Port Settings**. Enable RTSP where supported and check the port.
2. Select **Reolink**. Enter the streaming device IP, port and local account. Use channel 1 for a standalone camera or the assigned recorder channel.
3. Channel 1 uses `/Preview_01_main` or `/Preview_01_sub`. Channel 2 uses `/Preview_02_main` or `/Preview_02_sub`. Select quality and click **Connect**.
4. When connecting through the recorder check RTSP on the recorder itself. Try Low and verify that the selected stream is supported.

[Reolink ports](https://support.reolink.com/articles/900000621783-How-to-Configure-Reolink-Ports-Settings/) · [RTSP format](https://support.reolink.com/articles/900000630706-Introduction-to-RTSP/)

## Custom RTSP

1. Get the exact path from the vendor's manual. Select **Custom RTSP**. For `rtsp://10.44.0.9:8554/live` enter IP `10.44.0.9`, port `8554` and path `/live`.
2. You can paste a complete URL without credentials or tokens in the path field. Changing the destination clears the login and asks for confirmation. Verify it and enter credentials separately.
3. Click **Connect**. The path selects the stream and quality sets the output size. Use the vendor's path for additional channels.

Only private IPv4 addresses, simple paths and selected numeric options like `?channel=2&subtype=1` are supported. Paths are stored in clear text. Avoid secrets, cloud URLs, public addresses and hostnames.

## ONVIF and troubleshooting

- **Discovery**. Select **Find ONVIF**, choose a local adapter and click **Search**. After four seconds verify the device and click **Use address**. Only the IP is filled. Choose the right profile, RTSP port and channel.
- **No replies**. Check ONVIF support and settings. Multicast may be isolated between networks. Try entering the IP manually.
- **No signal**. Open **Diagnostics** from the three-dot menu. Verify the address, port, channel and local permissions. Try Low and reconnect. Check uncertain credentials before retrying.
- **Reopening**. Enable Remember in Windows and wait for live video. Update the address if it changes.
- **Privacy**. Keep ports closed to the internet. Report model, firmware, quality and symptoms without passwords, addresses, private images or settings files.
