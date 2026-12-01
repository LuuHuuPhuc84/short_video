import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  interpolate,
  Loop,
} from "remotion";

export interface WordTiming {
  word: string;
  startFrame: number;
  endFrame: number;
}

export interface SceneItem {
  scene: number;
  tag?: string;
  text: string;
  highlight: string;
  image: string;
  videoDurationInFrames?: number;
  startFrame: number;
  durationInFrames: number;
  words?: WordTiming[];
}

export interface ZenShortVideoProps {
  id?: string;
  book?: string;
  author?: string;
  chapter?: string;
  title?: string;
  titleHook?: string;
  showTitleHook?: boolean;
  subtitle?: string;
  fps?: number;
  width?: number;
  height?: number;
  durationInFrames?: number;
  audioFile?: string;
  thumbnailImage?: string;
  stylePreset?: "zen_amber" | "clean_natural" | "vintage_warm" | "film_contrast" | string;
  showHeroHeader?: boolean;
  scenes?: SceneItem[];
}

export type BookVideoProps = ZenShortVideoProps;

export interface StylePresetConfig {
  filter: string;
  washColor: string;
  vignette: string;
}

export const STYLE_PRESETS: Record<string, StylePresetConfig> = {
  zen_amber: {
    filter: "contrast(1.02) saturate(0.92) sepia(0.08)",
    washColor: "rgba(224, 169, 109, 0.04)",
    vignette: "radial-gradient(circle at 50% 50%, transparent 68%, rgba(0, 0, 0, 0.22) 100%)",
  },
  clean_natural: {
    filter: "none",
    washColor: "transparent",
    vignette: "none",
  },
  vintage_warm: {
    filter: "contrast(1.04) saturate(0.88) sepia(0.12)",
    washColor: "rgba(224, 169, 109, 0.06)",
    vignette: "radial-gradient(circle at 50% 50%, transparent 64%, rgba(0, 0, 0, 0.28) 100%)",
  },
  film_contrast: {
    filter: "contrast(1.06) saturate(0.95)",
    washColor: "rgba(10, 15, 30, 0.03)",
    vignette: "radial-gradient(circle at 50% 50%, transparent 70%, rgba(0, 0, 0, 0.20) 100%)",
  },
};

export const ZenShortVideo: React.FC<ZenShortVideoProps> = (props) => {
  const book = props.book || "NỬA CHÉN TRÀ";
  const author = props.author || "Nhìn Sâu Để Sống Nhẹ";
  const title =
    props.title || "TRIẾT LÝ SỐNG & BÀI HỌC CUỘC SỐNG";
  const rawTitleHook =
    props.titleHook || props.scenes?.[0]?.highlight || title.split(",")[0] || "";
  const titleHook = rawTitleHook.trim();
  // Bỏ hoàn toàn khung tiêu đề thứ 2 (TitleHookHeader) để tránh lặp lại tiêu đề sau khi hết 1s Thumbnail
  const shouldShowTitleHook = false;
  const audioFile = props.audioFile || "voiceover_ch2.wav";
  const thumbnailImage = props.thumbnailImage || "";
  const rawScenes = props.scenes || [];
  let accumulatedFrame = 0;
  const scenes: SceneItem[] = rawScenes.map((sc: any, idx: number) => {
    const startFrame = typeof sc.startFrame === "number" ? sc.startFrame : accumulatedFrame;
    const durationInFrames = sc.durationInFrames || 150;
    accumulatedFrame = startFrame + durationInFrames;
    const mediaFile = sc.image || sc.video || sc.backgroundVideo || "";
    return {
      ...sc,
      scene: sc.scene || idx + 1,
      startFrame,
      durationInFrames,
      image: mediaFile,
      highlight: sc.highlight || "",
      text: sc.text || "",
    };
  });
  const durationInFrames = props.durationInFrames || accumulatedFrame || 1800;
  const stylePresetKey = props.stylePreset || "zen_amber";
  const preset = STYLE_PRESETS[stylePresetKey] || STYLE_PRESETS.zen_amber;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#030712",
        fontFamily:
          "'Montserrat', 'SF Pro Display', 'Segoe UI', -apple-system, sans-serif",
        color: "#ffffff",
        overflow: "hidden",
      }}
    >
      {/* 0. THUMBNAIL COVER FRAME (FRAME 0 - 30, TỨC 1 GIÂY ĐẦU TIÊN):
          Bắt buộc hiển thị ảnh Thumbnail hoàn chỉnh 1080x1920 ở giây đầu tiên.
          Tối ưu 100% cho YouTube Shorts khi chọn ảnh bìa (chỉ cần kéo về frame 0).
          Sau 1s, cross-fade mượt mà sang video B-roll chuyển động. */}
      {thumbnailImage && (
        <Sequence from={0} durationInFrames={30}>
          <ThumbnailCoverFrame imageSrc={thumbnailImage} />
        </Sequence>
      )}

      {/* 1. Dynamic B-roll Scenes với hiệu ứng Ken Burns luân phiên & gối đầu chống chớp đen */}
      {scenes.map((scene: SceneItem, index: number) => {
        const nextScene = scenes[index + 1];
        // Kéo dài background vượt qua khoảng trống và gối đầu (overlap) 15 frame vào scene sau để cross-fade không bị đen
        const bgDuration = nextScene
          ? Math.max(
              scene.durationInFrames,
              nextScene.startFrame - scene.startFrame + 15
            )
          : Math.max(
              scene.durationInFrames,
              durationInFrames - scene.startFrame
            );

        return (
          <Sequence
            key={`bg-${scene.scene}`}
            from={scene.startFrame}
            durationInFrames={bgDuration}
          >
            <SceneBackground
              imageSrc={scene.image ? staticFile(scene.image) : ""}
              durationInFrames={bgDuration}
              index={index}
              videoDurationInFrames={scene.videoDurationInFrames}
              filter={preset.filter}
            />
          </Sequence>
        );
      })}

      {/* 2. Cinematic Lighting Gradient nhẹ theo Preset */}
      <CinematicGradientOverlay
        washColor={preset.washColor}
        vignette={preset.vignette}
      />

      {/* 3. Audio (Single Pre-mixed Voiceover + Piano BGM - Tránh crash Temp trên Windows) */}
      <Audio src={staticFile(audioFile)} volume={1.0} />

      {/* 4. Top persistent book & author badge xuyên suốt video (ẩn ở 100 frames cuối để nhường chỗ cho EndChannelCard) */}
      {durationInFrames > 120 ? (
        <Sequence from={0} durationInFrames={durationInFrames - 100}>
          <TopBookBadge book={book} author={author} />
        </Sequence>
      ) : (
        <TopBookBadge book={book} author={author} />
      )}

      {/* 5. TITLE HOOK HEADER: 2-3s đầu (Frame 0-80) tối ưu làm Hook thị giác & Thumbnail YouTube Shorts */}
      {shouldShowTitleHook && (
        <Sequence from={0} durationInFrames={80}>
          <TitleHookHeader titleHook={titleHook} />
        </Sequence>
      )}

      {/* 6. Cụm chữ phụ đề Lower-Third */}
      {scenes.map((scene: SceneItem) => (
        <Sequence
          key={`text-${scene.scene}`}
          from={scene.startFrame}
          durationInFrames={scene.durationInFrames}
        >
          <PacedCaptionCard scene={scene} />
        </Sequence>
      ))}

      {/* 7. Thẻ Kênh CTA "Ngẫm Mỗi Ngày" (Phương án 1): Hiện ở 100 frames cuối (~3.3 giây) */}
      {durationInFrames > 120 && (
        <Sequence from={durationInFrames - 100} durationInFrames={100}>
          <EndChannelCard />
        </Sequence>
      )}

      {/* 8. Neon Progress Bar */}
      <ProgressBar totalFrames={durationInFrames} />
    </AbsoluteFill>
  );
};

// Backward-compatible alias
export const BookVideoTNH = ZenShortVideo;

// 0. Component ThumbnailCoverFrame: Khung hình 1s đầu (Frame 0–30) hiển thị 100% hình Thumbnail Shorts
const ThumbnailCoverFrame: React.FC<{ imageSrc: string }> = ({ imageSrc }) => {
  const frame = useCurrentFrame();
  // Giữ nguyên 100% từ frame 0 đến 24, cross-fade mượt mà trong 5 frames (25–29) sang video B-roll
  const opacity = interpolate(frame, [24, 29], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill style={{ zIndex: 60, opacity }}>
      <Img
        src={staticFile(imageSrc)}
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
        }}
      />
    </AbsoluteFill>
  );
};

// Top Persistent Badge: Hiển thị thanh lịch tên sách và tác giả
const TopBookBadge: React.FC<{ book: string; author: string }> = ({
  book,
  author,
}) => {
  return (
    <div
      style={{
        position: "absolute",
        top: 130, // Vùng an toàn phía trên màn hình Shorts / TikTok
        left: 0,
        right: 0,
        display: "flex",
        justifyContent: "center",
        zIndex: 25,
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 10,
          backgroundColor: "rgba(3, 7, 18, 0.78)",
          border: "1px solid rgba(251, 191, 36, 0.35)",
          borderRadius: 30,
          padding: "8px 24px",
          backdropFilter: "blur(16px)",
          boxShadow: "0 6px 20px rgba(0, 0, 0, 0.5)",
        }}
      >
        <span style={{ fontSize: 20 }}>📖</span>
        <span
          style={{
            fontSize: 22,
            fontWeight: 800,
            letterSpacing: 1.5,
            color: "#fbbf24",
            textTransform: "uppercase",
          }}
        >
          {book}
        </span>
        <span style={{ color: "rgba(255, 255, 255, 0.4)", fontSize: 20 }}>•</span>
        <span
          style={{
            fontSize: 21,
            fontWeight: 700,
            letterSpacing: 0.8,
            color: "#f8fafc",
          }}
        >
          {author}
        </span>
      </div>
    </div>
  );
};

// Component TitleHookHeader: Tối ưu 1–2 giây đầu (Frame 0–55) làm Thumbnail tự động có CTR cao cho Shorts
const TitleHookHeader: React.FC<{
  titleHook: string;
}> = ({ titleHook }) => {
  const frame = useCurrentFrame();

  // Hiển thị rõ nét 100% từ frame 0 đến frame 65 (~2.2s), sau đó fade out mượt mà trong 15 frames tiếp theo (đến frame 80 ~ 2.67s)
  const fadeOut = interpolate(frame, [65, 80], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const exitTranslateY = interpolate(frame, [65, 80], [0, -30], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Chữ rất to, màu tương phản (trắng viền đen hoặc vàng), tối đa 6-8 chữ
  const fontSize = titleHook.length > 25 ? 54 : 64;

  return (
    <div
      style={{
        position: "absolute",
        top: 360, // Khoảng 1/3 trên màn hình, tránh che cạnh phải và đáy
        left: 60,
        right: 60,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        zIndex: 35,
        transform: `translateY(${exitTranslateY}px)`,
        opacity: fadeOut,
      }}
    >
      <div
        style={{
          backgroundColor: "rgba(10, 15, 30, 0.85)",
          border: "3px solid #fbbf24",
          borderRadius: 28,
          padding: "24px 38px",
          backdropFilter: "blur(24px)",
          boxShadow:
            "0 20px 50px rgba(0, 0, 0, 0.95), 0 0 40px rgba(251, 191, 36, 0.4)",
          textAlign: "center",
          maxWidth: 960,
          width: "100%",
        }}
      >
        <h1
          style={{
            margin: 0,
            fontSize,
            fontWeight: 900,
            lineHeight: 1.25,
            letterSpacing: 1.8,
            textTransform: "uppercase",
            color: "#fbbf24",
            textShadow:
              "0 4px 18px rgba(0, 0, 0, 1), 0 0 25px rgba(0, 0, 0, 0.9), 0 0 35px rgba(251, 191, 36, 0.6)",
            display: "inline-block",
            WebkitTextStroke: "1px rgba(0, 0, 0, 0.8)",
          }}
        >
          {titleHook}
        </h1>
      </div>
    </div>
  );
};

// Background Ken Burns & Video B-roll với slow-motion, loop chống đứng hình và chuyển cảnh cross-fade
const SceneBackground: React.FC<{
  imageSrc: string;
  durationInFrames: number;
  index: number;
  videoDurationInFrames?: number;
  filter?: string;
}> = ({ imageSrc, durationInFrames, index, videoDurationInFrames, filter }) => {
  const frame = useCurrentFrame();

  if (!imageSrc) {
    return <AbsoluteFill style={{ backgroundColor: "#0a0f1e" }} />;
  }

  const isVideo =
    imageSrc.toLowerCase().endsWith(".mp4") ||
    imageSrc.toLowerCase().endsWith(".webm");

  const isEven = index % 2 === 0;
  // Tự động Macro Crop (1.08x - 1.20x) cho video B-roll tự quay để giấu góc rộng và tập trung chi tiết điện ảnh
  const baseScale = isVideo ? 1.08 : 1.0;
  const targetScale = isVideo ? 1.20 : 1.12;
  const scale = isEven
    ? interpolate(frame, [0, durationInFrames], [baseScale, targetScale], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : interpolate(frame, [0, durationInFrames], [targetScale, baseScale], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });

  const translateY = interpolate(
    frame,
    [0, durationInFrames],
    [0, isEven ? -16 : 12],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );

  // Hiệu ứng hòa tan (cross-fade) 12 frame đầu cho các cảnh tiếp nối, loại bỏ hoàn toàn hiện tượng chớp đen
  const fadeIn =
    index > 0
      ? interpolate(frame, [0, 12], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 1;

  // Xử lý video B-roll mượt mà, triệt tiêu hoàn toàn lỗi giật lặp lại (No Loop jump cut)
  const origFrames = videoDurationInFrames || durationInFrames;
  // Tinh chỉnh tốc độ phát: nếu clip ngắn hơn cảnh, phát slow-motion (0.4x - 1.0x) để phủ kín phân cảnh
  const playbackRate =
    origFrames < durationInFrames
      ? Math.max(0.4, origFrames / durationInFrames)
      : 1.0;

  return (
    <AbsoluteFill style={{ overflow: "hidden", opacity: fadeIn }}>
      {isVideo ? (
        <OffthreadVideo
          src={imageSrc}
          muted
          playbackRate={playbackRate}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            transform: `scale(${scale}) translateY(${translateY}px)`,
            filter: filter || "none",
          }}
        />
      ) : (
        <Img
          src={imageSrc}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            transform: `scale(${scale}) translateY(${translateY}px)`,
            filter: filter || "none",
          }}
        />
      )}
    </AbsoluteFill>
  );
};

// QUY CHUẨN TÔNG MÀU THEO PRESET (ZEN AMBER / CLEAN NATURAL / VINTAGE...):
const CinematicGradientOverlay: React.FC<{
  washColor?: string;
  vignette?: string;
}> = ({ washColor, vignette }) => {
  if (!washColor && !vignette) return null;

  return (
    <AbsoluteFill style={{ pointerEvents: "none", zIndex: 5 }}>
      {washColor && washColor !== "transparent" && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            backgroundColor: washColor,
            mixBlendMode: "color",
          }}
        />
      )}
      {vignette && vignette !== "none" && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: vignette,
          }}
        />
      )}
    </AbsoluteFill>
  );
};

// Component hiển thị phụ đề cuốn chiếu 1 dòng (Giải pháp 1) với hiệu ứng Karaoke Word Pop
const KaraokeWordBounce: React.FC<{
  text: string;
  durationInFrames: number;
  wordTimings?: WordTiming[];
  sceneStartFrame?: number;
}> = ({ text, durationInFrames, wordTimings, sceneStartFrame = 0 }) => {
  const frame = useCurrentFrame();

  const words = React.useMemo(() => {
    // Ưu tiên 1: Dùng wordTimings chính xác từng từ từ Whisper / Forced Alignment
    if (wordTimings && wordTimings.length > 0) {
      const firstStart = wordTimings[0]?.startFrame ?? 0;
      // Tự động chuẩn hóa: Nếu wordTimings bị offset theo global time, tự động đưa về tương đối (relative) trong Scene
      const baseOffset =
        sceneStartFrame > 0 && firstStart >= sceneStartFrame
          ? sceneStartFrame
          : firstStart >= durationInFrames
          ? firstStart
          : 0;

      return wordTimings.map((wt) => ({
        word: wt.word.replace(/,,+/g, ","),
        start: Math.max(0, wt.startFrame - baseOffset),
        end: Math.max(1, wt.endFrame - baseOffset),
      }));
    }

    // Ưu tiên 2 (Fallback): Phân bổ thời lượng theo độ dài từ và dấu câu
    const rawWords = text.trim().split(/\s+/);
    if (rawWords.length === 0) return [];

    const weights = rawWords.map((w) => {
      let weight = Math.max(w.length, 2);
      if (/[.,!?;:…]$/.test(w)) {
        weight += 3;
      }
      return weight;
    });

    const totalWeight = weights.reduce((acc, val) => acc + val, 0);

    let curr = 0;
    return rawWords.map((word, i) => {
      const dur = Math.max(
        3,
        Math.round((weights[i] / totalWeight) * durationInFrames)
      );
      const start = curr;
      const end = i === rawWords.length - 1 ? durationInFrames : curr + dur;
      curr = end;
      return { word, start, end };
    });
  }, [text, durationInFrames, wordTimings, sceneStartFrame]);

  // GIẢI PHÁP 1 (Cỡ chữ lớn 48px): CHIA CỤM CUỐN CHIẾU 1 DÒNG (4–5 TỪ / <=22 KÝ TỰ)
  // Chia câu thoại thành từng cụm ngắn để chữ 48px LUÔN NẰM GỌN 1 DÒNG, không tràn mép ngang
  const chunks = React.useMemo(() => {
    if (words.length === 0) return [];

    const list: { words: typeof words; start: number; end: number }[] = [];
    let current: typeof words = [];
    let charCount = 0;

    for (let i = 0; i < words.length; i++) {
      const w = words[i];
      current.push(w);
      charCount += w.word.trim().length + 1;

      const cleanWord = w.word.trim();
      const hasPunctuation = /[.,!?;:…]$/.test(cleanWord);
      const isMaxWords = current.length >= 5 || charCount >= 24;
      const isGoodSplit = hasPunctuation && current.length >= 2;
      const isLast = i === words.length - 1;

      if (isLast || isMaxWords || isGoodSplit) {
        list.push({
          words: current,
          start: current[0].start,
          end: current[current.length - 1].end,
        });
        current = [];
        charCount = 0;
      }
    }

    if (current.length > 0) {
      if (list.length > 0 && current.length <= 2) {
        list[list.length - 1].words.push(...current);
        list[list.length - 1].end = current[current.length - 1].end;
      } else {
        list.push({
          words: current,
          start: current[0].start,
          end: current[current.length - 1].end,
        });
      }
    }

    return list;
  }, [words]);

  // Xác định chunk đang active tại frame hiện tại
  const activeChunk = React.useMemo(() => {
    if (chunks.length === 0) return null;

    for (let i = 0; i < chunks.length; i++) {
      const c = chunks[i];
      const next = chunks[i + 1];
      const chunkEnd = next ? next.start : durationInFrames;
      if (frame >= c.start && frame < chunkEnd) {
        return c;
      }
    }

    if (frame < chunks[0].start) return chunks[0];
    return chunks[chunks.length - 1];
  }, [chunks, frame, durationInFrames]);

  if (!activeChunk) return null;

  return (
    <div
      style={{
        fontSize: 48,
        lineHeight: 1.35,
        letterSpacing: 0.4,
        textAlign: "center",
        display: "flex",
        flexWrap: "nowrap",
        justifyContent: "center",
        alignItems: "center",
        columnGap: 12,
        whiteSpace: "nowrap",
      }}
    >
      {activeChunk.words.map((item, idx) => {
        const isCurrent = frame >= item.start && frame < item.end;
        const isPast = frame >= item.end;

        let scale = 1.0;
        let color = "rgba(255, 255, 255, 0.65)";
        let fontWeight = 600;
        let textShadow = "0 2px 8px rgba(0, 0, 0, 0.9)";

        if (isCurrent) {
          const progress =
            (frame - item.start) / Math.max(item.end - item.start, 1);
          // Hiệu ứng nảy nhẹ 1.16x để chữ 48px không va chạm từ kế bên
          scale = interpolate(progress, [0, 0.25, 1], [1.04, 1.16, 1.10], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          });
          color = "#fbbf24"; // Màu vàng kim hoàng gia rực rỡ
          fontWeight = 900;
          textShadow =
            "0 0 25px rgba(251, 191, 36, 0.95), 0 0 10px rgba(251, 191, 36, 0.8), 0 3px 12px rgba(0, 0, 0, 0.95)";
        } else if (isPast) {
          color = "#ffffff";
          fontWeight = 700;
          textShadow =
            "0 2px 10px rgba(0, 0, 0, 0.95), 0 0 12px rgba(0, 0, 0, 0.8)";
        }

        return (
          <span
            key={idx}
            style={{
              display: "inline-block",
              transform: `scale(${scale})`,
              transformOrigin: "center center",
              color,
              fontWeight,
              textShadow,
            }}
          >
            {item.word}
          </span>
        );
      })}
    </div>
  );
};

// Caption Card Lower-Third theo GIẢI PHÁP 1: Ôm gọn đúng 1 dòng duy nhất, cỡ chữ lớn 48px dễ đọc
const PacedCaptionCard: React.FC<{ scene: SceneItem }> = ({ scene }) => {
  return (
    <div
      style={{
        position: "absolute",
        bottom: 270, // Vùng an toàn chuẩn tránh caption TikTok / Shorts UI
        left: 24,
        right: 24,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        zIndex: 20,
      }}
    >
      <div
        style={{
          backgroundColor: "rgba(10, 15, 30, 0.82)",
          borderRadius: 24,
          padding: "16px 32px",
          border: "1px solid rgba(255, 255, 255, 0.16)",
          backdropFilter: "blur(20px)",
          boxShadow:
            "0 12px 36px rgba(0, 0, 0, 0.7), inset 0 1px 0 rgba(255, 255, 255, 0.2)",
          display: "inline-flex",
          justifyContent: "center",
          alignItems: "center",
          maxWidth: 1020,
        }}
      >
        {/* Lời thoại giọng đọc chạy cuốn chiếu 1 dòng duy nhất */}
        <KaraokeWordBounce
          text={scene.text}
          durationInFrames={scene.durationInFrames}
          wordTimings={scene.words}
          sceneStartFrame={scene.startFrame}
        />
      </div>
    </div>
  );
};

// Neon Progress Bar
const ProgressBar: React.FC<{ totalFrames: number }> = ({ totalFrames }) => {
  const frame = useCurrentFrame();
  const progress = Math.min((frame / totalFrames) * 100, 100);

  return (
    <div
      style={{
        position: "absolute",
        bottom: 0,
        left: 0,
        width: "100%",
        height: 7,
        backgroundColor: "rgba(255, 255, 255, 0.12)",
        zIndex: 30,
      }}
    >
      <div
        style={{
          width: `${progress}%`,
          height: "100%",
          backgroundColor: "#38bdf8",
          boxShadow: "0 0 12px #38bdf8",
        }}
      />
    </div>
  );
};

// Component Thẻ Kênh CTA "NỬA CHÉN TRÀ" (Hiện ở top 100 frames cuối, không che nhân vật ở giữa)
const EndChannelCard: React.FC = () => {
  const frame = useCurrentFrame();

  const opacity = interpolate(frame, [0, 15], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const translateY = interpolate(frame, [0, 15], [-20, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "absolute",
        top: 130, // Đưa lên đỉnh màn hình trong safe zone, giải phóng 100% trung tâm thị giác
        left: 0,
        right: 0,
        display: "flex",
        justifyContent: "center",
        zIndex: 40,
        transform: `translateY(${translateY}px)`,
        opacity,
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 12,
          backgroundColor: "rgba(3, 7, 18, 0.88)",
          border: "1.5px solid rgba(251, 191, 36, 0.6)",
          borderRadius: 36,
          padding: "10px 28px",
          backdropFilter: "blur(20px)",
          boxShadow:
            "0 8px 30px rgba(0, 0, 0, 0.7), 0 0 20px rgba(251, 191, 36, 0.3)",
        }}
      >
        <span style={{ fontSize: 26 }}>🍵</span>
        <span
          style={{
            fontSize: 24,
            fontWeight: 900,
            letterSpacing: 2,
            color: "#fbbf24",
            textTransform: "uppercase",
            textShadow: "0 2px 10px rgba(0, 0, 0, 0.8)",
          }}
        >
          NỬA CHÉN TRÀ
        </span>
        <span style={{ color: "rgba(251, 191, 36, 0.5)", fontSize: 20 }}>•</span>
        <span
          style={{
            fontSize: 22,
            fontWeight: 700,
            letterSpacing: 0.8,
            color: "#f8fafc",
          }}
        >
          Nhìn sâu để sống nhẹ
        </span>
      </div>
    </div>
  );
};
