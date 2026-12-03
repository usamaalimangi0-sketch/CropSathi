export type SupportedLang = 'en' | 'ur' | 'sd';

export const isRtlLanguage = (lang?: string): boolean => {
  return lang === 'ur' || lang === 'sd';
};

export const getRtlFontClass = (lang?: string): string => {
  if (lang === 'ur') return 'font-urdu';
  if (lang === 'sd') return 'font-sindhi';
  return '';
};

export const DIAGNOSIS_LABELS: Record<
  SupportedLang,
  {
    uploadedPhoto: string;
    reasoning: string;
    confidenceLevel: string;
    expertReviewRecommended: string;
    additionalInfoNeeded: string;
    symptoms: string;
    possibleCauses: string;
    alternativeCauses: string;
    recommendedActions: string;
    prevention: string;
    askAssistantTitle: string;
    askAssistantDesc: string;
    askAssistantBtn: string;
    disclaimerTitle: string;
  }
> = {
  en: {
    uploadedPhoto: 'Uploaded Leaf Photograph',
    reasoning: 'Visible Evidence & Pathologist Reasoning',
    confidenceLevel: 'Confidence Level',
    expertReviewRecommended: 'Expert Review Recommended',
    additionalInfoNeeded: 'Additional Information or Better Photo Needed',
    symptoms: 'Observable Symptoms',
    possibleCauses: 'Possible Contributing Causes',
    alternativeCauses: 'Alternative Causes to Rule Out',
    recommendedActions: 'Recommended Next Steps',
    prevention: 'Preventive & Cultural Practices',
    askAssistantTitle: 'Have questions about this condition?',
    askAssistantDesc: 'Discuss pest management and safe IPM options with the AI assistant.',
    askAssistantBtn: 'Ask Assistant',
    disclaimerTitle: 'Official Agricultural Advisory Notice:',
  },
  ur: {
    uploadedPhoto: 'اپ لوڈ کردہ پتے کی تصویر',
    reasoning: 'مشاہدہ کردہ شواہد اور زرعی تجزیہ',
    confidenceLevel: 'اعتماد کی سطح',
    expertReviewRecommended: 'زرعی ماہر سے تصدیق تجویز کی جاتی ہے',
    additionalInfoNeeded: 'مزید درکار معلومات یا بہتر تصویر',
    symptoms: 'مشاہدہ کردہ علامات',
    possibleCauses: 'ممکنہ وجوہات',
    alternativeCauses: 'متبادل ممکنہ وجوہات',
    recommendedActions: 'تجویز کردہ عملی اقدامات',
    prevention: 'حفاظتی اور پیشگی تدابیر',
    askAssistantTitle: 'اس مسئلے کے متعلق کوئی سوال ہے؟',
    askAssistantDesc: 'زرعی معاون سے محفوظ تدارک اور کھاد کے متعلق رہنمائی حاصل کریں۔',
    askAssistantBtn: 'معاون سے پوچھیں',
    disclaimerTitle: 'زرعی مشاورتی نوٹ:',
  },
  sd: {
    uploadedPhoto: 'اپلوڊ ڪيل پن جي تصوير',
    reasoning: 'ڏٺل شاهديون ۽ زرعي تجزيو',
    confidenceLevel: 'اعتماد جي سطح',
    expertReviewRecommended: 'زرعي ماهر کان تصديق جي سفارش ڪئي وئي آهي',
    additionalInfoNeeded: 'وڌيڪ گهربل معلومات يا بهتر تصوير',
    symptoms: 'ڏٺل علامتون',
    possibleCauses: 'ممڪن سبب',
    alternativeCauses: 'ٻيا ممڪن سبب',
    recommendedActions: 'تجويز ڪيل عملي قدم',
    prevention: 'حفاظتي ۽ اڳواٽ اپاءَ',
    askAssistantTitle: 'ڇا هن مسئلي بابت ڪو سوال آهي؟',
    askAssistantDesc: 'زرعي مددگار کان محفوظ بچاءُ ۽ سنڀال بابت رهنمائي حاصل ڪريو۔',
    askAssistantBtn: 'مددگار کان پڇو',
    disclaimerTitle: 'زرعي مشوري جو نوٽيس:',
  },
};
