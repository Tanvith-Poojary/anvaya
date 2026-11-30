import { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Edit3,
  HelpCircle,
  Mic,
  MicOff,
  RotateCcw,
  Save,
  Send,
  Sparkles,
  UserPlus,
  Volume2,
  XCircle,
} from 'lucide-react';
import { BUCKET_LABELS, CATEGORY_LABELS, UI_TRANSLATIONS } from '../i18n/translations';
import {
  checkDuplicateVisit,
  completeFollowUp,
  createVisit,
  DuplicateVisitApiError,
  parseVoiceTranscript,
  transcribeVoiceAudio,
  updateVisit,
} from '../services/api';
import {
  getSpeechRecognitionCtor,
  isMediaRecorderSupported,
  isSpeechRecognitionSupported,
  isSpeechSynthesisSupported,
  mapSpeechErrorMessage,
  pickSupportedAudioMimeType,
  playMicCue,
  requestMicrophoneStream,
  speakText,
  SpeechRecognitionLike,
  stopMediaStream,
  stopSpeaking,
} from '../services/voice';
import {
  AppSection,
  Beneficiary,
  BeneficiaryCategory,
  BeneficiaryDetail,
  FollowUp,
  ParsedVisitDraft,
  SupportedLanguage,
  Visit,
  VoiceParseResponse,
  WorkReport,
} from '../types/anvaya';

interface VoiceAssistantViewProps {
  language: SupportedLanguage;
  speechEnabled: boolean;
  autoStartSignal: number;
  onDataChanged: () => Promise<void>;
  onNavigate: (section: AppSection) => void;
}

interface VoiceLogEntry {
  id: number;
  userText: string;
  replyText: string;
  timestamp: string;
}

const IDLE_BARS = Array.from({ length: 16 }, () => 8);

export function VoiceAssistantView({
  language,
  speechEnabled,
  autoStartSignal,
  onDataChanged,
  onNavigate,
}: VoiceAssistantViewProps) {
  const copy = UI_TRANSLATIONS[language];
  const speechSupported = isSpeechRecognitionSupported();
  const mediaRecorderSupported = isMediaRecorderSupported();
  const ttsSupported = isSpeechSynthesisSupported();

  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [voiceMode, setVoiceMode] = useState<'browser' | 'local'>(
    speechSupported ? 'browser' : 'local'
  );
  const [waveformBars, setWaveformBars] = useState<number[]>(IDLE_BARS);

  const [transcript, setTranscript] = useState('');
  const [interimTranscript, setInterimTranscript] = useState('');
  const [confidence, setConfidence] = useState<number | null>(null);
  const [editingTranscript, setEditingTranscript] = useState(false);

  const [voiceError, setVoiceError] = useState<string | null>(null);
  const [statusBanner, setStatusBanner] = useState<{
    type: 'success' | 'info' | 'warning';
    text: string;
  } | null>(null);

  const [parseResult, setParseResult] = useState<VoiceParseResponse | null>(null);
  const [draft, setDraft] = useState<ParsedVisitDraft | null>(null);
  const [awaitingConfirmation, setAwaitingConfirmation] = useState(false);
  const [editingDraft, setEditingDraft] = useState(false);
  const [createNewBeneficiary, setCreateNewBeneficiary] = useState(true);
  const [newVillage, setNewVillage] = useState('');
  const [newAge, setNewAge] = useState('');
  const [saving, setSaving] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [voiceLog, setVoiceLog] = useState<VoiceLogEntry[]>([]);
  const [selectedChecklistCategory, setSelectedChecklistCategory] =
    useState<BeneficiaryCategory>('maternal_health');
  const [duplicateVisits, setDuplicateVisits] = useState<Visit[]>([]);
  const [pendingVoiceFollowup, setPendingVoiceFollowup] = useState<FollowUp | null>(null);
  const [pendingVoiceVisitUpdate, setPendingVoiceVisitUpdate] = useState<{
    existing: Visit;
    patch: ParsedVisitDraft;
  } | null>(null);

  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const mediaChunksRef = useRef<Blob[]>([]);
  const discardLocalAudioRef = useRef(false);
  const cloudSpeechBlockedRef = useRef(!speechSupported);
  const activeCaptureModeRef = useRef<'browser' | 'local'>(
    speechSupported ? 'browser' : 'local'
  );
  const streamRef = useRef<MediaStream | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const rafRef = useRef<number | null>(null);

  const finalTranscriptRef = useRef('');
  const confidenceRef = useRef<number | null>(null);
  const awaitingConfirmationRef = useRef(false);
  const draftRef = useRef<ParsedVisitDraft | null>(null);
  const languageRef = useRef<SupportedLanguage>(language);
  const speechEnabledRef = useRef(speechEnabled);
  const lastInputWasVoiceRef = useRef(false);
  const autoStartedCounterRef = useRef(0);

  useEffect(() => {
    awaitingConfirmationRef.current = awaitingConfirmation;
  }, [awaitingConfirmation]);

  useEffect(() => {
    draftRef.current = draft;
  }, [draft]);

  useEffect(() => {
    languageRef.current = language;
  }, [language]);

  useEffect(() => {
    speechEnabledRef.current = speechEnabled;
  }, [speechEnabled]);

  useEffect(() => {
    if (!isRecording) {
      setRecordingSeconds(0);
      return;
    }
    const timer = window.setInterval(() => {
      setRecordingSeconds((sec) => sec + 1);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [isRecording]);

  useEffect(() => {
    return () => {
      cleanupAudioResources();
      stopSpeaking();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (autoStartSignal > 0 && autoStartSignal !== autoStartedCounterRef.current) {
      autoStartedCounterRef.current = autoStartSignal;
      if ((speechSupported || mediaRecorderSupported) && !isRecording) {
        void startListening();
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoStartSignal]);

  function cleanupAudioResources() {
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    if (recognitionRef.current) {
      try {
        recognitionRef.current.onresult = null;
        recognitionRef.current.onerror = null;
        recognitionRef.current.onend = null;
        recognitionRef.current.stop();
      } catch {
        // ignore stop errors
      }
      recognitionRef.current = null;
    }
    if (mediaRecorderRef.current) {
      try {
        if (mediaRecorderRef.current.state !== 'inactive') {
          discardLocalAudioRef.current = true;
          mediaRecorderRef.current.stop();
        }
      } catch {
        // ignore stop errors
      }
      mediaRecorderRef.current = null;
    }
    stopMediaStream(streamRef.current);
    streamRef.current = null;
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {});
      audioCtxRef.current = null;
    }
    setWaveformBars(IDLE_BARS);
  }

  function startWaveformLoop(stream: MediaStream) {
    try {
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      audioCtxRef.current = ctx;
      const source = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 64;
      source.connect(analyser);

      const dataArray = new Uint8Array(analyser.frequencyBinCount);
      const tick = () => {
        analyser.getByteFrequencyData(dataArray);
        const bars = Array.from({ length: 16 }, (_, idx) => {
          const val = dataArray[idx % dataArray.length] || 0;
          return Math.max(8, Math.min(42, Math.round(8 + (val / 255) * 34)));
        });
        setWaveformBars(bars);
        rafRef.current = requestAnimationFrame(tick);
      };
      rafRef.current = requestAnimationFrame(tick);
    } catch {
      // Waveform visualization is non-critical; speech recognition can continue
    }
  }

  function speakReply(text: string, listenAfter = false) {
    if (!text.trim()) return;
    if (!speechEnabledRef.current || !ttsSupported) {
      return;
    }
    setIsSpeaking(true);
    speakText(text, languageRef.current, {
      enabled: speechEnabledRef.current,
      onStart: () => setIsSpeaking(true),
      onEnd: () => {
        setIsSpeaking(false);
        if (
          listenAfter &&
          lastInputWasVoiceRef.current &&
          !cloudSpeechBlockedRef.current &&
          isSpeechRecognitionSupported()
        ) {
          void startListening();
        }
      },
    });
  }

  async function transcribeRecordedAudio(audioBlob: Blob) {
    setIsProcessing(true);
    setVoiceError(null);
    try {
      const result = await transcribeVoiceAudio(audioBlob, languageRef.current);
      const recognised = (result.transcript || '').trim();
      setTranscript(recognised);
      setConfidence(result.confidence);
      if (!recognised) {
        setVoiceError(
          'Could not hear clear words in the recording. Please tap the microphone and speak again.'
        );
        return;
      }
      await processTranscript(recognised, result.confidence);
    } catch (err) {
      setVoiceError(
        err instanceof Error ? err.message : 'Local speech transcription failed.'
      );
      setEditingTranscript(true);
    } finally {
      setIsProcessing(false);
    }
  }

  async function startListening() {
    if (isRecording) {
      stopListening();
      return;
    }

    const Ctor = getSpeechRecognitionCtor();
    if (!Ctor && !mediaRecorderSupported) {
      setVoiceError(
        'Microphone capture is not supported in this browser. Please type or edit the transcript below.'
      );
      setEditingTranscript(true);
      return;
    }

    stopSpeaking();
    setIsSpeaking(false);
    setVoiceError(null);
    setStatusBanner(null);
    setInterimTranscript('');
    finalTranscriptRef.current = '';
    confidenceRef.current = null;
    lastInputWasVoiceRef.current = true;
    mediaChunksRef.current = [];
    discardLocalAudioRef.current = false;

    let stream: MediaStream;
    try {
      stream = await requestMicrophoneStream();
      streamRef.current = stream;
      startWaveformLoop(stream);
      playMicCue('start', speechEnabledRef.current);
    } catch (err) {
      const msg =
        err instanceof Error
          ? err.message
          : 'Microphone access was blocked. Allow microphone permission in your browser.';
      setVoiceError(msg);
      return;
    }

    const useBrowserSpeech = Boolean(Ctor) && !cloudSpeechBlockedRef.current;
    activeCaptureModeRef.current = useBrowserSpeech ? 'browser' : 'local';
    setVoiceMode(activeCaptureModeRef.current);

    if (mediaRecorderSupported) {
      try {
        const mimeType = pickSupportedAudioMimeType();
        const recorder = mimeType
          ? new MediaRecorder(stream, { mimeType })
          : new MediaRecorder(stream);

        recorder.ondataavailable = (ev) => {
          if (ev.data && ev.data.size > 0) {
            mediaChunksRef.current.push(ev.data);
          }
        };

        recorder.onstop = () => {
          const shouldDiscard = discardLocalAudioRef.current;
          const chunks = [...mediaChunksRef.current];
          const recMime = recorder.mimeType || 'audio/webm';
          mediaRecorderRef.current = null;
          mediaChunksRef.current = [];

          if (shouldDiscard || activeCaptureModeRef.current !== 'local') {
            return;
          }

          setIsRecording(false);
          cleanupAudioResources();
          const blob = new Blob(chunks, { type: recMime });
          if (blob.size < 500) {
            setVoiceError('Recording was too short. Please tap the mic and speak clearly.');
            return;
          }
          void transcribeRecordedAudio(blob);
        };

        mediaRecorderRef.current = recorder;
        recorder.start(250);
      } catch {
        mediaRecorderRef.current = null;
      }
    }

    if (!useBrowserSpeech || !Ctor) {
      setIsRecording(true);
      return;
    }

    const recognition = new Ctor();
    recognition.lang = languageRef.current;
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => {
      setIsRecording(true);
    };

    recognition.onresult = (event) => {
      let interim = '';
      let finalChunk = finalTranscriptRef.current;
      let latestConf: number | null = confidenceRef.current;

      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const result = event.results[i];
        const alt = result[0];
        if (!alt) continue;
        if (result.isFinal) {
          finalChunk = `${finalChunk} ${alt.transcript}`.trim();
          if (typeof alt.confidence === 'number' && alt.confidence > 0) {
            latestConf = alt.confidence;
          }
        } else {
          interim += alt.transcript;
        }
      }

      finalTranscriptRef.current = finalChunk;
      confidenceRef.current = latestConf;
      setTranscript(finalChunk);
      setInterimTranscript(interim.trim());
      setConfidence(latestConf);
    };

    recognition.onerror = (event) => {
      if (
        (event.error === 'network' || event.error === 'service-not-allowed') &&
        mediaRecorderRef.current
      ) {
        // Seamless automatic fallback to local Whisper transcription without dropping mic
        cloudSpeechBlockedRef.current = true;
        activeCaptureModeRef.current = 'local';
        setVoiceMode('local');
        setVoiceError(null);
        setIsRecording(true);
        try {
          recognition.onresult = null;
          recognition.onerror = null;
          recognition.onend = null;
          recognition.abort();
        } catch {
          // ignore abort errors
        }
        recognitionRef.current = null;
        return;
      }

      if (event.error !== 'aborted') {
        setVoiceError(mapSpeechErrorMessage(event.error));
      }
    };

    recognition.onend = () => {
      if (activeCaptureModeRef.current !== 'browser') {
        return;
      }
      discardLocalAudioRef.current = true;
      setIsRecording(false);
      cleanupAudioResources();
      const spokenText = finalTranscriptRef.current.trim();
      setInterimTranscript('');
      if (spokenText) {
        void processTranscript(spokenText, confidenceRef.current);
      }
    };

    recognitionRef.current = recognition;
    try {
      recognition.start();
    } catch {
      if (mediaRecorderRef.current) {
        cloudSpeechBlockedRef.current = true;
        activeCaptureModeRef.current = 'local';
        setVoiceMode('local');
        setIsRecording(true);
      } else {
        cleanupAudioResources();
        setIsRecording(false);
        setVoiceError('Unable to start speech recognition.');
      }
    }
  }

  function stopListening() {
    playMicCue('stop', speechEnabledRef.current);
    if (activeCaptureModeRef.current === 'local' && mediaRecorderRef.current) {
      if (mediaRecorderRef.current.state !== 'inactive') {
        discardLocalAudioRef.current = false;
        mediaRecorderRef.current.stop();
        return;
      }
    }
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        cleanupAudioResources();
        setIsRecording(false);
      }
    } else {
      cleanupAudioResources();
      setIsRecording(false);
    }
  }

  function appendVoiceLog(userText: string, replyText: string) {
    if (!userText.trim() || !replyText.trim()) return;
    const nowLabel = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    setVoiceLog((prev) =>
      [{ id: Date.now(), userText, replyText, timestamp: nowLabel }, ...prev].slice(0, 6)
    );
  }

  async function processTranscript(textToParse: string, recConfidence: number | null) {
    const cleaned = textToParse.trim();
    if (!cleaned) {
      setVoiceError('No speech was captured. Please tap the microphone and try again.');
      return;
    }

    setIsProcessing(true);
    setVoiceError(null);
    try {
      const response = await parseVoiceTranscript({
        transcript: cleaned,
        language: languageRef.current,
        recognition_confidence: recConfidence,
        awaiting_confirmation: awaitingConfirmationRef.current,
      });

      // Handle voice confirmation turns while a draft, duplicate, followup, or update is pending
      if (awaitingConfirmationRef.current) {
        if (response.intent === 'confirmation_yes') {
          if (pendingVoiceFollowup) {
            appendVoiceLog(cleaned, `Marked ${pendingVoiceFollowup.beneficiary_name}'s follow-up completed.`);
            await handleConfirmVoiceFollowup(pendingVoiceFollowup);
            return;
          }
          if (pendingVoiceVisitUpdate) {
            appendVoiceLog(cleaned, `Updated ${pendingVoiceVisitUpdate.existing.beneficiary_name}'s visit.`);
            await handleConfirmVoiceVisitUpdate();
            return;
          }
          if (draftRef.current) {
            appendVoiceLog(cleaned, 'Confirmed and saved visit record.');
            await handleSaveDraft(draftRef.current, cleaned, duplicateVisits.length > 0);
            return;
          }
        }
        if (draftRef.current && response.intent === 'confirmation_update' && response.visit_draft) {
          const patch = response.visit_draft;
          const base = draftRef.current;
          const nextPreg = patch.pregnancy_months ?? base.pregnancy_months;
          const nextFollowLabel = patch.follow_up_label || base.follow_up_label;
          const updatedNoteParts: string[] = [];
          if (nextPreg) {
            updatedNoteParts.push(`${nextPreg} months pregnant`);
          }
          if (nextFollowLabel) {
            updatedNoteParts.push(`Follow-up requested for ${nextFollowLabel}`);
          }
          const merged: ParsedVisitDraft = {
            ...base,
            beneficiary_id: patch.beneficiary_name ? patch.beneficiary_id : base.beneficiary_id,
            beneficiary_name: patch.beneficiary_name || base.beneficiary_name,
            beneficiary_exists: patch.beneficiary_name
              ? patch.beneficiary_exists
              : base.beneficiary_exists,
            visit_date: patch.visit_date || base.visit_date,
            visit_date_label: patch.visit_date_label || base.visit_date_label,
            pregnancy_months: nextPreg,
            visit_category:
              patch.pregnancy_months !== null ? 'maternal_health' : base.visit_category,
            follow_up_date: patch.follow_up_date || base.follow_up_date,
            follow_up_label: nextFollowLabel,
            notes: updatedNoteParts.length ? `${updatedNoteParts.join('; ')}.` : base.notes,
          };
          const updatedReply = `Updated: ${merged.beneficiary_name}, visit ${
            merged.visit_date_label || merged.visit_date
          }${merged.pregnancy_months ? `, ${merged.pregnancy_months} months pregnant` : ''}${
            merged.follow_up_date
              ? `, follow-up on ${merged.follow_up_label || merged.follow_up_date}`
              : ''
          }. Should I save this visit?`;
          setDraft(merged);
          setParseResult({
            ...response,
            spoken_reply: updatedReply,
            visit_draft: merged,
          });
          setAwaitingConfirmation(true);
          setEditingDraft(false);
          appendVoiceLog(cleaned, updatedReply);
          speakReply(updatedReply, true);
          return;
        }
        if (response.intent === 'confirmation_no') {
          setAwaitingConfirmation(false);
          if (draftRef.current) {
            setEditingDraft(true);
          } else {
            setPendingVoiceFollowup(null);
            setPendingVoiceVisitUpdate(null);
          }
          setStatusBanner({
            type: 'info',
            text: 'Not saved. You can edit the details or speak a new sentence.',
          });
          appendVoiceLog(cleaned, response.spoken_reply);
          speakReply(response.spoken_reply, false);
          return;
        }
        if (response.intent === 'confirmation_repeat') {
          const repeatMsg =
            parseResult?.spoken_reply || response.spoken_reply;
          appendVoiceLog(cleaned, repeatMsg);
          speakReply(repeatMsg, true);
          return;
        }
      }

      setParseResult(response);
      appendVoiceLog(cleaned, response.spoken_reply);
      setDuplicateVisits([]);
      setPendingVoiceFollowup(null);
      setPendingVoiceVisitUpdate(null);

      if (response.intent === 'voice_complete_followup') {
        const fup = (response.query_result?.followup as FollowUp | null | undefined) || null;
        setDraft(null);
        if (fup) {
          setPendingVoiceFollowup(fup);
          setAwaitingConfirmation(true);
          speakReply(response.spoken_reply, true);
        } else {
          setAwaitingConfirmation(false);
          speakReply(response.spoken_reply, false);
        }
        return;
      }

      if (response.intent === 'voice_update_visit') {
        const existing = (response.query_result?.existing_visit as Visit | null | undefined) || null;
        setDraft(null);
        if (existing && response.visit_draft) {
          setPendingVoiceVisitUpdate({ existing, patch: response.visit_draft });
          setAwaitingConfirmation(true);
          speakReply(response.spoken_reply, true);
        } else {
          setAwaitingConfirmation(false);
          speakReply(response.spoken_reply, false);
        }
        return;
      }

      if (response.intent === 'record_visit' && response.visit_draft) {
        setDraft(response.visit_draft);
        setSelectedChecklistCategory(response.visit_draft.visit_category);
        setCreateNewBeneficiary(!response.visit_draft.beneficiary_exists);
        setNewVillage('');
        setNewAge('');
        if (response.visit_draft.beneficiary_name && response.visit_draft.visit_date) {
          try {
            const dup = await checkDuplicateVisit({
              beneficiary_id: response.visit_draft.beneficiary_id,
              beneficiary_name: response.visit_draft.beneficiary_name,
              visit_date: response.visit_draft.visit_date,
              visit_category: response.visit_draft.visit_category,
            });
            if (dup.has_duplicate) {
              setDuplicateVisits(dup.matching_visits);
            }
          } catch {
            // non-fatal; POST /api/visits also enforces duplicate check
          }
        }
        if (response.clarification_needed) {
          setAwaitingConfirmation(false);
          setEditingDraft(true);
          speakReply(response.spoken_reply, false);
        } else {
          setAwaitingConfirmation(true);
          setEditingDraft(false);
          speakReply(response.spoken_reply, true);
        }
        return;
      }

      // Query or unrelated or unclear
      setDraft(null);
      setAwaitingConfirmation(false);
      setEditingDraft(false);
      speakReply(response.spoken_reply, false);
    } catch (err) {
      setVoiceError(
        err instanceof Error ? err.message : 'Failed to reach ANVAYA backend.'
      );
    } finally {
      setIsProcessing(false);
    }
  }

  async function handleConfirmVoiceFollowup(followup: FollowUp) {
    setSaving(true);
    setVoiceError(null);
    try {
      await completeFollowUp(followup.id);
      setPendingVoiceFollowup(null);
      setAwaitingConfirmation(false);
      setParseResult(null);
      const msg = `Marked ${followup.beneficiary_name}'s follow-up reminder as completed.`;
      setStatusBanner({ type: 'success', text: msg });
      speakReply(msg, false);
      await onDataChanged();
    } catch (err) {
      setVoiceError(err instanceof Error ? err.message : 'Could not complete reminder.');
    } finally {
      setSaving(false);
    }
  }

  async function handleConfirmVoiceVisitUpdate() {
    if (!pendingVoiceVisitUpdate) return;
    const { existing, patch } = pendingVoiceVisitUpdate;
    setSaving(true);
    setVoiceError(null);
    try {
      await updateVisit(existing.id, {
        confirmed: true,
        pregnancy_months: patch.pregnancy_months ?? undefined,
        blood_pressure: patch.blood_pressure ?? undefined,
        ifa_tablets: patch.ifa_tablets ?? undefined,
        danger_signs: patch.danger_signs || undefined,
        risk_level: patch.danger_signs ? patch.risk_level : undefined,
        follow_up_date: patch.follow_up_date ?? undefined,
      });
      setPendingVoiceVisitUpdate(null);
      setAwaitingConfirmation(false);
      setParseResult(null);
      const msg = `Updated saved visit record for ${existing.beneficiary_name}.`;
      setStatusBanner({ type: 'success', text: msg });
      speakReply(msg, false);
      await onDataChanged();
    } catch (err) {
      setVoiceError(err instanceof Error ? err.message : 'Could not update saved visit.');
    } finally {
      setSaving(false);
    }
  }

  async function handleSaveDraft(
    currentDraft: ParsedVisitDraft,
    transcriptText: string,
    allowDuplicate = false
  ) {
    if (!currentDraft.beneficiary_name || !currentDraft.visit_date) {
      setVoiceError('Beneficiary name and visit date are required before saving.');
      return;
    }

    setSaving(true);
    setVoiceError(null);
    try {
      const result = await createVisit({
        beneficiary_id: currentDraft.beneficiary_exists ? currentDraft.beneficiary_id : null,
        beneficiary_name: currentDraft.beneficiary_name.trim(),
        visit_date: currentDraft.visit_date,
        visit_category: currentDraft.visit_category,
        pregnancy_months: currentDraft.pregnancy_months,
        blood_pressure: currentDraft.blood_pressure,
        ifa_tablets: currentDraft.ifa_tablets,
        danger_signs: currentDraft.danger_signs,
        risk_level: currentDraft.risk_level,
        notes: currentDraft.notes.trim(),
        follow_up_date: currentDraft.follow_up_date || null,
        follow_up_reason: currentDraft.notes.trim() || undefined,
        confirmed: true,
        allow_duplicate: allowDuplicate,
        create_new_beneficiary: !currentDraft.beneficiary_exists && createNewBeneficiary,
        new_beneficiary_village: newVillage.trim(),
        new_beneficiary_age: newAge.trim() ? Number(newAge.trim()) : null,
        raw_transcript: transcriptText,
        language: languageRef.current,
      });

      setAwaitingConfirmation(false);
      setDraft(null);
      setDuplicateVisits([]);
      setParseResult(null);
      setEditingDraft(false);

      const savedMsg = result.created_new_beneficiary
        ? `Saved! Created new profile for ${result.visit.beneficiary_name} and recorded today's visit${
            result.follow_up ? ` with follow-up on ${result.follow_up.due_date}` : ''
          }.`
        : `Visit saved for ${result.visit.beneficiary_name}${
            result.follow_up ? ` and follow-up scheduled for ${result.follow_up.due_date}` : ''
          }.`;

      setStatusBanner({ type: 'success', text: savedMsg });
      speakReply(savedMsg, false);
      await onDataChanged();
    } catch (err) {
      if (err instanceof DuplicateVisitApiError) {
        setDuplicateVisits(err.matchingVisits);
        setVoiceError(null);
        speakReply(err.message, false);
      } else {
        setVoiceError(err instanceof Error ? err.message : 'Could not save visit.');
      }
    } finally {
      setSaving(false);
    }
  }

  function handleDiscardDraft() {
    stopSpeaking();
    setAwaitingConfirmation(false);
    setDraft(null);
    setDuplicateVisits([]);
    setPendingVoiceFollowup(null);
    setPendingVoiceVisitUpdate(null);
    setParseResult(null);
    setEditingDraft(false);
    setStatusBanner({
      type: 'info',
      text: 'Draft cancelled. Nothing was saved to the database.',
    });
  }

  async function handleCompleteInlineFollowUp(id: number) {
    try {
      await completeFollowUp(id);
      await onDataChanged();
      if (parseResult?.query_result) {
        // Re-run query so UI reflects live SQLite state
        await processTranscript(transcript, confidence);
      }
    } catch (err) {
      setVoiceError(err instanceof Error ? err.message : 'Could not update follow-up.');
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Browser capability & honest guidance */}
      {!speechSupported && !mediaRecorderSupported && (
        <div className="alert alert-warning">
          <AlertTriangle size={20} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <strong>Microphone capture is unavailable in this browser.</strong>
            <div>
              Use Google Chrome or Microsoft Edge with microphone permission enabled for live voice
              input, or type/edit a visit sentence below.
            </div>
          </div>
        </div>
      )}

      {voiceError && (
        <div className="alert alert-danger" role="alert">
          <XCircle size={20} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>{voiceError}</div>
        </div>
      )}

      {statusBanner && (
        <div
          className={`alert ${
            statusBanner.type === 'success'
              ? 'alert-success'
              : statusBanner.type === 'warning'
                ? 'alert-warning'
                : 'alert-info'
          }`}
        >
          <CheckCircle2 size={20} style={{ flexShrink: 0, marginTop: 2 }} />
          <div style={{ flex: 1 }}>
            <div>{statusBanner.text}</div>
            {statusBanner.type === 'success' && (
              <div style={{ display: 'flex', gap: 8, marginTop: 10, flexWrap: 'wrap' }}>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => onNavigate('reports')}
                >
                  View Reports &amp; Visits
                </button>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => onNavigate('followups')}
                >
                  View Follow-ups
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Main Microphone Stage */}
      <section className="voice-stage-card" aria-label="Voice input controls">
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', justifyContent: 'center' }}>
          <span className="badge badge-teal">Language: {language}</span>
          <span className="badge badge-neutral">
            {voiceMode === 'local'
              ? 'Local Whisper Mic Mode (Offline-Ready)'
              : 'Live Speech Mode'}
          </span>
          {isRecording && (
            <span className="badge badge-danger">
              REC 00:{String(recordingSeconds).padStart(2, '0')}
            </span>
          )}
          {awaitingConfirmation && (
            <span className="badge badge-warning">
              Say or tap: "Yes, save it" / "No, change it" / "Repeat that"
            </span>
          )}
          {isSpeaking && (
            <span className="badge badge-success">
              <Volume2 size={13} /> Speaking reply...
            </span>
          )}
        </div>

        <div className={`mic-halo ${isRecording ? 'recording' : ''}`}>
          <button
            type="button"
            className={`mic-button ${isRecording ? 'recording' : ''}`}
            onClick={() => {
              if (isRecording) {
                stopListening();
              } else {
                void startListening();
              }
            }}
            aria-label={isRecording ? copy.tapToStop : copy.tapToSpeak}
          >
            {isRecording ? <MicOff size={36} /> : <Mic size={38} />}
            <span style={{ fontSize: '0.78rem', fontWeight: 700 }}>
              {isRecording ? copy.tapToStop : copy.tapToSpeak}
            </span>
          </button>
        </div>

        {/* Live Microphone Waveform */}
        <div className="waveform" aria-hidden="true">
          {waveformBars.map((height, idx) => (
            <div
              key={idx}
              className={`wave-bar ${isRecording ? '' : 'idle'}`}
              style={{ height: `${height}px` }}
            />
          ))}
        </div>

        <div style={{ fontSize: '0.92rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
          {isRecording
            ? voiceMode === 'local'
              ? 'Recording locally — speak clearly, then tap the microphone to transcribe.'
              : copy.listening
            : isProcessing
              ? voiceMode === 'local'
                ? 'Transcribing speech locally & organising visit details...'
                : 'Understanding your message...'
              : awaitingConfirmation
                ? 'Confirm by speaking ("Yes, save it") or using the buttons below.'
                : 'Tap the microphone and speak naturally about a visit or ask a question.'}
        </div>

        {/* Recognised Transcript + Correction Option */}
        <div className="transcript-box">
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              gap: 8,
              flexWrap: 'wrap',
            }}
          >
            <span className="field-label">RECOGNISED TRANSCRIPT</span>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              {confidence !== null && (
                <span
                  className={`badge ${
                    confidence < 0.65 ? 'badge-warning' : 'badge-neutral'
                  }`}
                >
                  {Math.round(confidence * 100)}% confidence
                </span>
              )}
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setEditingTranscript((prev) => !prev)}
              >
                <Edit3 size={14} />
                <span>{editingTranscript ? 'Hide Editor' : 'Edit Transcript'}</span>
              </button>
            </div>
          </div>

          {!editingTranscript ? (
            <p className="transcript-text">
              {transcript || interimTranscript ? (
                <>
                  <span>{transcript}</span>
                  {interimTranscript && (
                    <span className="interim-text"> {interimTranscript}</span>
                  )}
                </>
              ) : (
                <span style={{ color: 'var(--text-muted)', fontWeight: 500 }}>
                  Your spoken words will appear here live...
                </span>
              )}
            </p>
          ) : (
            <div style={{ marginTop: 10, display: 'flex', flexDirection: 'column', gap: 10 }}>
              <textarea
                className="textarea"
                rows={3}
                value={transcript}
                onChange={(e) => setTranscript(e.target.value)}
                placeholder="Type or correct the recognised sentence here..."
              />
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={!transcript.trim() || isProcessing}
                  onClick={() => {
                    lastInputWasVoiceRef.current = false;
                    void processTranscript(transcript, null);
                  }}
                >
                  <Send size={15} />
                  <span>Analyse Transcript</span>
                </button>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* Warnings for Low Confidence / Mixed Language */}
      {parseResult && (parseResult.confidence_warning || parseResult.mixed_language_detected) && (
        <div className="alert alert-warning">
          <AlertTriangle size={20} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            {parseResult.confidence_warning && (
              <div>
                <strong>Low speech recognition confidence:</strong> Please verify the transcript
                above before saving.
              </div>
            )}
            {parseResult.mixed_language_detected && (
              <div>
                <strong>Mixed-language speech detected:</strong> Check the recognised text and use{' '}
                <em>Edit Transcript</em> if any name or date needs correction.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Smart Visit Checklist (category-guided documentation without medical diagnosis) */}
      <SmartVisitChecklistCard
        category={draft?.visit_category || selectedChecklistCategory}
        draft={draft}
        onSelectCategory={(cat) => setSelectedChecklistCategory(cat)}
      />

      {/* Clarification / Unrelated Guidance */}
      {parseResult && parseResult.clarification_needed && (
        <section className="card" style={{ borderColor: '#fedf89' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
            <HelpCircle size={20} color="#b54708" />
            <h3 className="section-title" style={{ fontSize: '1.08rem' }}>
              Needs Clarification
            </h3>
          </div>
          <p style={{ margin: '0 0 12px', color: 'var(--text-main)' }}>
            {parseResult.clarification_prompt || parseResult.spoken_reply}
          </p>
          {parseResult.guidance_examples.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              <span className="field-label">You can say something like:</span>
              {parseResult.guidance_examples.slice(0, 3).map((ex, idx) => (
                <div key={idx} className="example-chip">
                  "{ex}"
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* Structured Visit Confirmation Card */}
      {draft && (
        <section
          className="card"
          style={{
            borderColor: 'var(--primary)',
            borderWidth: 2,
            boxShadow: 'var(--shadow-md)',
          }}
        >
          <div className="section-header" style={{ marginBottom: 14 }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                <h3 className="section-title" style={{ fontSize: '1.15rem' }}>
                  Confirm Household Visit Record
                </h3>
                <span className="badge badge-warning">Pending Confirmation</span>
              </div>
              <p className="section-subtitle">
                {parseResult?.spoken_reply ||
                  'Review the extracted details carefully before saving.'}
              </p>
            </div>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => {
                if (parseResult?.spoken_reply) {
                  speakReply(parseResult.spoken_reply, false);
                }
              }}
            >
              <RotateCcw size={15} />
              <span>Repeat</span>
            </button>
          </div>

          {!draft.beneficiary_exists && draft.beneficiary_name && (
            <div className="alert alert-info" style={{ marginBottom: 14 }}>
              <UserPlus size={20} style={{ flexShrink: 0, marginTop: 2 }} />
              <div style={{ flex: 1 }}>
                <strong>
                  {draft.beneficiary_name} is not in your existing beneficiary list.
                </strong>
                <div style={{ marginTop: 4 }}>
                  <label style={{ display: 'inline-flex', alignItems: 'center', gap: 8, cursor: 'pointer' }}>
                    <input
                      type="checkbox"
                      checked={createNewBeneficiary}
                      onChange={(e) => setCreateNewBeneficiary(e.target.checked)}
                    />
                    <span>Create a new demo beneficiary profile for {draft.beneficiary_name}</span>
                  </label>
                </div>
              </div>
            </div>
          )}

          {(draft.risk_level !== 'normal' || draft.danger_signs) && (
            <div
              className={`alert ${draft.risk_level === 'high' ? 'alert-danger' : 'alert-warning'}`}
              style={{ marginBottom: 14 }}
            >
              <AlertTriangle size={20} style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>
                  {draft.risk_level === 'high'
                    ? 'Observation Outside Standard Range — Share with ANM / PHC per ASHA Protocol'
                    : 'Recorded Symptom Note for Follow-up'}
                </strong>
                <div>{draft.danger_signs}</div>
              </div>
            </div>
          )}

          {duplicateVisits.length > 0 && (
            <div className="alert alert-warning" style={{ marginBottom: 16 }}>
              <AlertTriangle size={20} style={{ flexShrink: 0, marginTop: 2 }} />
              <div style={{ flex: 1 }}>
                <strong>
                  A similar visit record already exists. Would you like to review it?
                </strong>
                <div style={{ fontSize: '0.88rem', marginTop: 4 }}>
                  Review the existing saved visit below before deciding. ANVAYA will never delete or
                  overwrite an existing record automatically.
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginTop: 10 }}>
                  {duplicateVisits.map((existing) => (
                    <div
                      key={existing.id}
                      style={{
                        padding: '10px 12px',
                        borderRadius: 10,
                        background: '#ffffff',
                        border: '1px solid #f7b267',
                        fontSize: '0.88rem',
                      }}
                    >
                      <div style={{ fontWeight: 700 }}>
                        Existing Visit #{existing.id} — {existing.beneficiary_name} (
                        {existing.visit_date})
                      </div>
                      <div style={{ color: 'var(--text-secondary)', marginTop: 2 }}>
                        {CATEGORY_LABELS[existing.visit_category]}
                        {existing.blood_pressure ? ` · BP ${existing.blood_pressure}` : ''}
                        {existing.follow_up_date ? ` · Follow-up ${existing.follow_up_date}` : ''}
                      </div>
                      {existing.notes && <div style={{ marginTop: 4 }}>{existing.notes}</div>}
                    </div>
                  ))}
                </div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 10 }}>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    disabled={saving}
                    onClick={() => void handleSaveDraft(draft, transcript, true)}
                  >
                    Save Both Separately
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={handleDiscardDraft}
                  >
                    Keep Existing (Cancel New)
                  </button>
                </div>
              </div>
            </div>
          )}

          {!editingDraft ? (
            <div className="form-grid" style={{ marginBottom: 18 }}>
              <div className="transcript-box">
                <div className="field-label">BENEFICIARY NAME</div>
                <div style={{ fontWeight: 700, fontSize: '1.05rem', marginTop: 4 }}>
                  {draft.beneficiary_name || 'Not specified'}
                </div>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                  {draft.beneficiary_exists
                    ? `Existing Profile (${draft.beneficiary_id})`
                    : 'New Profile Required'}
                </div>
              </div>

              <div className="transcript-box">
                <div className="field-label">VISIT DATE</div>
                <div style={{ fontWeight: 700, fontSize: '1.05rem', marginTop: 4 }}>
                  {draft.visit_date || 'Not specified'}
                </div>
                {draft.visit_date_label && (
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                    Recognised as "{draft.visit_date_label}"
                  </div>
                )}
              </div>

              <div className="transcript-box">
                <div className="field-label">VISIT CATEGORY</div>
                <div style={{ fontWeight: 700, fontSize: '1.05rem', marginTop: 4 }}>
                  {CATEGORY_LABELS[draft.visit_category]}
                </div>
              </div>

              <div className="transcript-box">
                <div className="field-label">PREGNANCY / FOLLOW-UP</div>
                <div style={{ fontWeight: 700, fontSize: '1.02rem', marginTop: 4 }}>
                  {draft.pregnancy_months ? `${draft.pregnancy_months} months pregnant` : 'N/A'}
                  {' · '}
                  {draft.follow_up_date
                    ? `Follow-up: ${draft.follow_up_date}${
                        draft.follow_up_label ? ` (${draft.follow_up_label})` : ''
                      }`
                    : 'No follow-up date'}
                </div>
              </div>

              {(draft.blood_pressure || draft.ifa_tablets !== null || draft.danger_signs) && (
                <div className="transcript-box" style={{ gridColumn: '1 / -1' }}>
                  <div className="field-label">CLINICAL VITALS & ALERTS</div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, marginTop: 6, alignItems: 'center' }}>
                    {draft.blood_pressure && (
                      <span className="badge badge-neutral">BP: {draft.blood_pressure}</span>
                    )}
                    {draft.ifa_tablets !== null && (
                      <span className="badge badge-teal">IFA Tablets: {draft.ifa_tablets}</span>
                    )}
                    {draft.danger_signs && (
                      <span
                        className={`badge ${
                          draft.risk_level === 'high' ? 'badge-danger' : 'badge-warning'
                        }`}
                      >
                        {draft.danger_signs}
                      </span>
                    )}
                  </div>
                </div>
              )}

              <div className="transcript-box" style={{ gridColumn: '1 / -1' }}>
                <div className="field-label">NOTES</div>
                <div style={{ marginTop: 4 }}>{draft.notes}</div>
              </div>
            </div>
          ) : (
            <div className="form-grid" style={{ marginBottom: 18 }}>
              <div className="field-group">
                <label className="field-label">Beneficiary Name</label>
                <input
                  className="input"
                  value={draft.beneficiary_name || ''}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      beneficiary_name: e.target.value,
                      beneficiary_exists: false,
                      beneficiary_id: null,
                    })
                  }
                />
              </div>

              <div className="field-group">
                <label className="field-label">Visit Date</label>
                <input
                  type="date"
                  className="input"
                  value={draft.visit_date || ''}
                  onChange={(e) => setDraft({ ...draft, visit_date: e.target.value })}
                />
              </div>

              <div className="field-group">
                <label className="field-label">Visit Category</label>
                <select
                  className="select"
                  value={draft.visit_category}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      visit_category: e.target.value as BeneficiaryCategory,
                    })
                  }
                >
                  {Object.entries(CATEGORY_LABELS).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </div>

              <div className="field-group">
                <label className="field-label">Pregnancy Duration (months)</label>
                <input
                  type="number"
                  min={1}
                  max={10}
                  className="input"
                  value={draft.pregnancy_months ?? ''}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      pregnancy_months: e.target.value ? Number(e.target.value) : null,
                    })
                  }
                />
              </div>

              <div className="field-group">
                <label className="field-label">Follow-up Date</label>
                <input
                  type="date"
                  className="input"
                  value={draft.follow_up_date || ''}
                  onChange={(e) =>
                    setDraft({ ...draft, follow_up_date: e.target.value || null })
                  }
                />
              </div>

              <div className="field-group">
                <label className="field-label">Blood Pressure (e.g. 120/80)</label>
                <input
                  className="input"
                  placeholder="e.g. 145/95"
                  value={draft.blood_pressure || ''}
                  onChange={(e) =>
                    setDraft({ ...draft, blood_pressure: e.target.value || null })
                  }
                />
              </div>

              <div className="field-group">
                <label className="field-label">IFA / Iron Tablets Given</label>
                <input
                  type="number"
                  min={0}
                  max={500}
                  className="input"
                  value={draft.ifa_tablets ?? ''}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      ifa_tablets: e.target.value ? Number(e.target.value) : null,
                    })
                  }
                />
              </div>

              <div className="field-group">
                <label className="field-label">Danger Signs / Alerts</label>
                <input
                  className="input"
                  placeholder="e.g. Swelling, High BP"
                  value={draft.danger_signs}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      danger_signs: e.target.value,
                      risk_level: e.target.value.trim() ? 'attention' : 'normal',
                    })
                  }
                />
              </div>

              {!draft.beneficiary_exists && createNewBeneficiary && (
                <div className="field-group">
                  <label className="field-label">Village / Area (New Profile)</label>
                  <input
                    className="input"
                    placeholder="e.g., Hebbale"
                    value={newVillage}
                    onChange={(e) => setNewVillage(e.target.value)}
                  />
                </div>
              )}

              {!draft.beneficiary_exists && createNewBeneficiary && (
                <div className="field-group">
                  <label className="field-label">Age (Optional, New Profile)</label>
                  <input
                    type="number"
                    min={0}
                    max={120}
                    className="input"
                    value={newAge}
                    onChange={(e) => setNewAge(e.target.value)}
                  />
                </div>
              )}

              <div className="field-group" style={{ gridColumn: '1 / -1' }}>
                <label className="field-label">Visit Notes</label>
                <textarea
                  className="textarea"
                  rows={2}
                  value={draft.notes}
                  onChange={(e) => setDraft({ ...draft, notes: e.target.value })}
                />
              </div>
            </div>
          )}

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
            <button
              type="button"
              className="btn btn-primary"
              disabled={
                saving ||
                duplicateVisits.length > 0 ||
                !draft.beneficiary_name ||
                !draft.visit_date ||
                (!draft.beneficiary_exists && !createNewBeneficiary)
              }
              onClick={() => void handleSaveDraft(draft, transcript)}
            >
              <Save size={18} />
              <span>
                {saving
                  ? 'Saving...'
                  : duplicateVisits.length > 0
                    ? 'Review Duplicate Above'
                    : 'Confirm & Save Visit'}
              </span>
            </button>

            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => {
                setEditingDraft((prev) => !prev);
                setAwaitingConfirmation(false);
              }}
            >
              <Edit3 size={18} />
              <span>{editingDraft ? 'Preview Summary' : 'Edit Details'}</span>
            </button>

            <button
              type="button"
              className="btn btn-danger-outline"
              onClick={handleDiscardDraft}
            >
              <XCircle size={18} />
              <span>Cancel</span>
            </button>
          </div>
        </section>
      )}

      {/* Voice Follow-up Completion Confirmation Card */}
      {pendingVoiceFollowup && (
        <section className="card" style={{ borderColor: 'var(--teal)', borderWidth: 2 }}>
          <div className="section-header" style={{ marginBottom: 12 }}>
            <div>
              <span className="badge badge-warning">Pending Confirmation</span>
              <h3 className="section-title" style={{ fontSize: '1.12rem', marginTop: 6 }}>
                Confirm Follow-up Completion
              </h3>
              <p className="section-subtitle">{parseResult?.spoken_reply}</p>
            </div>
          </div>
          <div className="transcript-box" style={{ marginBottom: 14 }}>
            <div style={{ fontWeight: 700 }}>{pendingVoiceFollowup.beneficiary_name}</div>
            <div style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', marginTop: 4 }}>
              Due: {pendingVoiceFollowup.due_date} · {pendingVoiceFollowup.reason}
            </div>
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
            <button
              type="button"
              className="btn btn-primary"
              disabled={saving}
              onClick={() => void handleConfirmVoiceFollowup(pendingVoiceFollowup)}
            >
              <CheckCircle2 size={18} />
              <span>{saving ? 'Updating...' : 'Confirm Mark Completed'}</span>
            </button>
            <button
              type="button"
              className="btn btn-danger-outline"
              onClick={() => {
                setPendingVoiceFollowup(null);
                setAwaitingConfirmation(false);
              }}
            >
              <XCircle size={18} />
              <span>Cancel</span>
            </button>
          </div>
        </section>
      )}

      {/* Voice Saved-Visit Correction Confirmation Card */}
      {pendingVoiceVisitUpdate && (
        <section className="card" style={{ borderColor: 'var(--primary)', borderWidth: 2 }}>
          <div className="section-header" style={{ marginBottom: 12 }}>
            <div>
              <span className="badge badge-warning">Pending Confirmation</span>
              <h3 className="section-title" style={{ fontSize: '1.12rem', marginTop: 6 }}>
                Confirm Update to Previous Visit
              </h3>
              <p className="section-subtitle">{parseResult?.spoken_reply}</p>
            </div>
          </div>
          <div className="form-grid" style={{ marginBottom: 14 }}>
            <div className="transcript-box">
              <div className="field-label">EXISTING SAVED VISIT</div>
              <div style={{ fontWeight: 700, marginTop: 4 }}>
                {pendingVoiceVisitUpdate.existing.beneficiary_name} (
                {pendingVoiceVisitUpdate.existing.visit_date})
              </div>
              <div style={{ fontSize: '0.86rem', color: 'var(--text-secondary)', marginTop: 4 }}>
                {pendingVoiceVisitUpdate.existing.notes || 'No previous notes'}
              </div>
            </div>
            <div className="transcript-box">
              <div className="field-label">REQUESTED CORRECTION</div>
              <div style={{ fontWeight: 700, marginTop: 4 }}>
                {pendingVoiceVisitUpdate.patch.pregnancy_months
                  ? `${pendingVoiceVisitUpdate.patch.pregnancy_months} months pregnant`
                  : ''}
                {pendingVoiceVisitUpdate.patch.blood_pressure
                  ? ` BP ${pendingVoiceVisitUpdate.patch.blood_pressure}`
                  : ''}
                {pendingVoiceVisitUpdate.patch.ifa_tablets !== null
                  ? ` IFA ${pendingVoiceVisitUpdate.patch.ifa_tablets} tablets`
                  : ''}
                {pendingVoiceVisitUpdate.patch.follow_up_date
                  ? ` Follow-up ${pendingVoiceVisitUpdate.patch.follow_up_date}`
                  : ''}
              </div>
            </div>
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
            <button
              type="button"
              className="btn btn-primary"
              disabled={saving}
              onClick={() => void handleConfirmVoiceVisitUpdate()}
            >
              <Save size={18} />
              <span>{saving ? 'Updating...' : 'Confirm & Update Record'}</span>
            </button>
            <button
              type="button"
              className="btn btn-danger-outline"
              onClick={() => {
                setPendingVoiceVisitUpdate(null);
                setAwaitingConfirmation(false);
              }}
            >
              <XCircle size={18} />
              <span>Cancel</span>
            </button>
          </div>
        </section>
      )}

      {/* Database Voice Query Response Card */}
      {parseResult &&
        parseResult.query_result &&
        !pendingVoiceFollowup &&
        !pendingVoiceVisitUpdate && (
          <VoiceQueryResultCard
            spokenReply={parseResult.spoken_reply}
            queryResult={parseResult.query_result}
            onSpeak={() => speakReply(parseResult.spoken_reply, false)}
            onCompleteFollowUp={handleCompleteInlineFollowUp}
            onNavigate={onNavigate}
          />
        )}

      {/* Quick Database Lookup Buttons */}
      <section className="card">
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
          <Sparkles size={18} color="var(--teal)" />
          <h3 className="section-title" style={{ fontSize: '1.05rem' }}>
            Quick Database Lookups &amp; Voice Examples
          </h3>
        </div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 12 }}>
          {[
            { label: "Today's Summary", query: "Give me a summary of today's visits." },
            { label: 'Tomorrow Follow-ups', query: 'Who needs a follow-up tomorrow?' },
            { label: 'Follow-ups This Week', query: 'Who needs a follow-up this week?' },
            { label: 'Weekly Report', query: 'Generate my weekly report.' },
            { label: 'Recent Visits', query: 'Show my recent visits.' },
          ].map((btn) => (
            <button
              key={btn.label}
              type="button"
              className="btn btn-secondary btn-sm"
              disabled={isProcessing}
              onClick={() => {
                lastInputWasVoiceRef.current = false;
                setTranscript(btn.query);
                void processTranscript(btn.query, null);
              }}
            >
              {btn.label}
            </button>
          ))}
        </div>
        <div className="cards-grid">
          <div className="example-chip">
            <strong>Record Visit:</strong> "I visited Lakshmi today. She is seven months pregnant
            and needs a check-up on Friday."
          </div>
          <div className="example-chip">
            <strong>Kannada + English (Kanglish):</strong> "Lakshmi ge next Friday checkup ide,
            reminder haaku."
          </div>
          <div className="example-chip">
            <strong>Complete Follow-up:</strong> "Mark Meena's follow-up as completed."
          </div>
          <div className="example-chip">
            <strong>Correct Saved Record:</strong> "Correct Lakshmi's last visit: BP is 125 over
            80, follow-up on Monday."
          </div>
          <div className="example-chip">
            <strong>Beneficiary &amp; Report:</strong> "Show me Lakshmi's details." or "Generate
            my weekly report."
          </div>
        </div>
      </section>

      {/* Session Voice Interaction Log */}
      {voiceLog.length > 0 && (
        <section className="card">
          <h3 className="section-title" style={{ fontSize: '1.05rem', marginBottom: 10 }}>
            Recent Session Interactions
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {voiceLog.map((entry) => (
              <div key={entry.id} className="transcript-box">
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                  <span className="field-label">YOU ({entry.timestamp})</span>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    style={{ minHeight: 28, padding: '2px 8px' }}
                    onClick={() => speakReply(entry.replyText, false)}
                    title="Replay ANVAYA reply"
                  >
                    <Volume2 size={13} />
                  </button>
                </div>
                <div style={{ fontWeight: 600, marginTop: 2 }}>"{entry.userText}"</div>
                <div style={{ fontSize: '0.88rem', color: 'var(--primary-dark)', marginTop: 4 }}>
                  ANVAYA: {entry.replyText}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

const CHECKLIST_FIELDS_BY_CATEGORY: Record<
  BeneficiaryCategory,
  Array<{ label: string; check: (d: ParsedVisitDraft) => boolean }>
> = {
  maternal_health: [
    { label: 'Beneficiary Name', check: (d) => Boolean(d.beneficiary_name) },
    { label: 'Visit Date', check: (d) => Boolean(d.visit_date) },
    { label: 'Pregnancy Month / ANC Stage', check: (d) => d.pregnancy_months !== null },
    { label: 'BP / Observation Notes', check: (d) => Boolean(d.blood_pressure || d.danger_signs) },
    { label: 'Follow-up Reminder Date', check: (d) => Boolean(d.follow_up_date) },
  ],
  child_health: [
    { label: 'Child / Mother Name', check: (d) => Boolean(d.beneficiary_name) },
    { label: 'Visit Date', check: (d) => Boolean(d.visit_date) },
    { label: 'Observations / Notes', check: (d) => Boolean(d.notes && d.notes.length > 5) },
    { label: 'Next Check-up Date', check: (d) => Boolean(d.follow_up_date) },
  ],
  immunisation: [
    { label: 'Beneficiary Name', check: (d) => Boolean(d.beneficiary_name) },
    { label: 'Visit / Dose Date', check: (d) => Boolean(d.visit_date) },
    { label: 'Vaccine / Dose Details', check: (d) => Boolean(d.notes && d.notes.length > 5) },
    { label: 'Next Due Date', check: (d) => Boolean(d.follow_up_date) },
  ],
  general_followup: [
    { label: 'Beneficiary Name', check: (d) => Boolean(d.beneficiary_name) },
    { label: 'Visit Date', check: (d) => Boolean(d.visit_date) },
    { label: 'Visit Notes / Observation', check: (d) => Boolean(d.notes && d.notes.length > 5) },
    { label: 'Follow-up Date', check: (d) => Boolean(d.follow_up_date) },
  ],
};

function SmartVisitChecklistCard({
  category,
  draft,
  onSelectCategory,
}: {
  category: BeneficiaryCategory;
  draft: ParsedVisitDraft | null;
  onSelectCategory: (cat: BeneficiaryCategory) => void;
}) {
  const items = CHECKLIST_FIELDS_BY_CATEGORY[category];
  const filledCount = draft ? items.filter((item) => item.check(draft)).length : 0;

  return (
    <section className="card">
      <div className="section-header" style={{ marginBottom: 10 }}>
        <div>
          <h3 className="section-title" style={{ fontSize: '1.05rem' }}>
            Smart Visit Checklist
          </h3>
          <p className="section-subtitle">
            {draft
              ? `${filledCount} of ${items.length} details filled from speech. Missing items are highlighted.`
              : 'Select visit type, then speak the details — ANVAYA checks what is recorded without diagnosing or prescribing.'}
          </p>
        </div>
        <span className="badge badge-teal">{CATEGORY_LABELS[category]}</span>
      </div>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 12 }}>
        {(Object.keys(CATEGORY_LABELS) as BeneficiaryCategory[]).map((cat) => (
          <button
            key={cat}
            type="button"
            className={`btn btn-sm ${category === cat ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => onSelectCategory(cat)}
          >
            {CATEGORY_LABELS[cat]}
          </button>
        ))}
      </div>

      <div className="checklist-grid">
        {items.map((item) => {
          const done = draft ? item.check(draft) : false;
          return (
            <div
              key={item.label}
              className={`checklist-item ${done ? 'complete' : draft ? 'missing' : ''}`}
            >
              <CheckCircle2
                size={16}
                color={done ? '#0F6B63' : draft ? '#B54708' : '#7A8D9E'}
                style={{ flexShrink: 0 }}
              />
              <div>
                <div style={{ fontWeight: 700, fontSize: '0.88rem' }}>{item.label}</div>
                <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary)' }}>
                  {done ? 'Recorded' : draft ? 'Missing — edit or speak to add' : 'Waiting for voice input'}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}

interface VoiceQueryResultCardProps {
  spokenReply: string;
  queryResult: Record<string, unknown>;
  onSpeak: () => void;
  onCompleteFollowUp: (id: number) => Promise<void>;
  onNavigate: (section: AppSection) => void;
}

function VoiceQueryResultCard({
  spokenReply,
  queryResult,
  onSpeak,
  onCompleteFollowUp,
  onNavigate,
}: VoiceQueryResultCardProps) {
  const resultType = String(queryResult.type || '');
  const items = (queryResult.items as FollowUp[] | undefined) || [];
  const visits = (queryResult.visits as Visit[] | undefined) || [];
  const beneficiary = queryResult.beneficiary as BeneficiaryDetail | null | undefined;
  const beneficiaries = (queryResult.items as Beneficiary[] | undefined) || [];
  const report = queryResult.report as WorkReport | undefined;

  return (
    <section className="card" style={{ borderColor: 'var(--teal)' }}>
      <div className="section-header" style={{ marginBottom: 12 }}>
        <div>
          <span className="badge badge-teal">Database Result</span>
          <h3 className="section-title" style={{ fontSize: '1.1rem', marginTop: 6 }}>
            {spokenReply}
          </h3>
        </div>
        <button type="button" className="btn btn-secondary btn-sm" onClick={onSpeak}>
          <Volume2 size={15} />
          <span>Read Aloud</span>
        </button>
      </div>

      {(resultType === 'followups_week' ||
        resultType === 'followups_tomorrow' ||
        resultType === 'pending_reminders') && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {items.length === 0 ? (
            <p style={{ color: 'var(--text-secondary)', margin: 0 }}>No matching follow-ups.</p>
          ) : (
            items.map((item) => (
              <div
                key={item.id}
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  gap: 10,
                  padding: '12px',
                  borderRadius: 10,
                  background: 'var(--bg-page)',
                  border: '1px solid var(--border)',
                  flexWrap: 'wrap',
                }}
              >
                <div>
                  <div style={{ fontWeight: 700 }}>{item.beneficiary_name}</div>
                  <div style={{ fontSize: '0.86rem', color: 'var(--text-secondary)' }}>
                    Due: {item.due_date} · {item.reason}
                  </div>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <span
                    className={`badge ${
                      item.bucket === 'overdue'
                        ? 'badge-danger'
                        : item.bucket === 'due_today'
                          ? 'badge-warning'
                          : 'badge-teal'
                    }`}
                  >
                    {BUCKET_LABELS[item.bucket]}
                  </span>
                  {item.status === 'pending' && (
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      onClick={() => void onCompleteFollowUp(item.id)}
                    >
                      Mark Done
                    </button>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {(resultType === 'today_summary' || resultType === 'recent_visits') && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {visits.length === 0 ? (
            <p style={{ color: 'var(--text-secondary)', margin: 0 }}>No visits found.</p>
          ) : (
            visits.map((v) => (
              <div
                key={v.id}
                style={{
                  padding: '12px',
                  borderRadius: 10,
                  background: 'var(--bg-page)',
                  border: '1px solid var(--border)',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                  <strong>{v.beneficiary_name}</strong>
                  <span className="badge badge-teal">{CATEGORY_LABELS[v.visit_category]}</span>
                </div>
                <div style={{ fontSize: '0.86rem', color: 'var(--text-secondary)', marginTop: 4 }}>
                  Visit: {v.visit_date}
                  {v.follow_up_date ? ` · Follow-up: ${v.follow_up_date}` : ''}
                </div>
                {v.notes && <div style={{ marginTop: 6, fontSize: '0.9rem' }}>{v.notes}</div>}
              </div>
            ))
          )}
        </div>
      )}

      {resultType === 'beneficiaries_list' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {beneficiaries.length === 0 ? (
            <p style={{ color: 'var(--text-secondary)', margin: 0 }}>No matching beneficiaries.</p>
          ) : (
            beneficiaries.map((b) => (
              <div
                key={b.id}
                style={{
                  padding: '12px',
                  borderRadius: 10,
                  background: 'var(--bg-page)',
                  border: '1px solid var(--border)',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                  <strong>
                    {b.name} ({b.id})
                  </strong>
                  <span className="badge badge-teal">{CATEGORY_LABELS[b.category]}</span>
                </div>
                <div style={{ fontSize: '0.86rem', color: 'var(--text-secondary)', marginTop: 4 }}>
                  Village: {b.village || 'N/A'}
                  {b.next_follow_up_date ? ` · Next follow-up: ${b.next_follow_up_date}` : ''}
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {resultType === 'work_report' && report && (
        <div className="transcript-box">
          <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
            <strong>
              {report.period === 'daily' ? 'Daily' : 'Weekly'} Work Report ({report.start_date} to{' '}
              {report.end_date})
            </strong>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => onNavigate('reports')}
            >
              Open &amp; Export Full Report
            </button>
          </div>
          <p style={{ margin: '8px 0 0', fontSize: '0.92rem' }}>{report.narrative_summary}</p>
        </div>
      )}

      {resultType === 'beneficiary_detail' && beneficiary && (
        <div className="transcript-box">
          <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
            <div>
              <strong style={{ fontSize: '1.1rem' }}>{beneficiary.name}</strong>{' '}
              <span className="badge badge-neutral">{beneficiary.id}</span>
            </div>
            <span className="badge badge-teal">{CATEGORY_LABELS[beneficiary.category]}</span>
          </div>
          <div style={{ marginTop: 8, fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
            {beneficiary.age !== null ? `Age ${beneficiary.age} · ` : ''}
            {beneficiary.village ? `Village: ${beneficiary.village} · ` : ''}
            {beneficiary.pregnancy_months
              ? `${beneficiary.pregnancy_months} months pregnant · `
              : ''}
            Next follow-up: {beneficiary.next_follow_up_date || 'None scheduled'}
          </div>
          {beneficiary.notes && <p style={{ margin: '8px 0 0' }}>{beneficiary.notes}</p>}
          <div style={{ marginTop: 10, fontSize: '0.86rem', color: 'var(--text-secondary)' }}>
            Recorded visits: {beneficiary.visits.length}
          </div>
        </div>
      )}
    </section>
  );
}
