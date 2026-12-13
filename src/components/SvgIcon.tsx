import React from 'react';
import {
  Building2,
  CheckCircle2,
  Clock,
  Coffee,
  Coins,
  HeartPulse,
  MapPin,
  MessageCircle,
  Sparkles,
  TrainFront,
  User,
} from 'lucide-react';

export const SvgIcon: React.FC<{ name?: string; size?: number; color?: string }> = ({
  name = 'sparkles',
  size = 28,
  color = 'currentColor',
}) => {
  switch (name) {
    case 'coffee':
      return <Coffee size={size} color={color} strokeWidth={2.2} />;
    case 'train':
      return <TrainFront size={size} color={color} strokeWidth={2.2} />;
    case 'clock':
      return <Clock size={size} color={color} strokeWidth={2.2} />;
    case 'coins':
      return <Coins size={size} color={color} strokeWidth={2.2} />;
    case 'building':
      return <Building2 size={size} color={color} strokeWidth={2.2} />;
    case 'map-pin':
      return <MapPin size={size} color={color} strokeWidth={2.2} />;
    case 'heart':
      return <HeartPulse size={size} color={color} strokeWidth={2.2} />;
    case 'user':
      return <User size={size} color={color} strokeWidth={2.2} />;
    case 'check':
      return <CheckCircle2 size={size} color={color} strokeWidth={2.2} />;
    case 'chat':
      return <MessageCircle size={size} color={color} strokeWidth={2.2} />;
    default:
      return <Sparkles size={size} color={color} strokeWidth={2.2} />;
  }
};
